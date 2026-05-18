"""
AI Bot Utilities
Gemini API integration for:
  1. Natural-language expense parsing → structured ExpenseParseResult
  2. Bill text parsing → line items list
All failures are explicit — no silent hallucinations, no saved amounts without confirmation.
"""

import json
import time
import logging
import re
import requests
from django.conf import settings

logger = logging.getLogger(__name__)

GEMINI_URL = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'


def _call_gemini(prompt: str, system_prompt: str = '') -> tuple[str, int]:
    """
    Low-level Gemini API call.
    Returns (response_text, latency_ms).
    Raises RuntimeError if the API call fails.
    """
    api_key = settings.GEMINI_API_KEY
    if not api_key:
        raise RuntimeError('GEMINI_API_KEY is not configured.')

    model = settings.GEMINI_MODEL
    url = GEMINI_URL.format(model=model)

    payload = {
        'contents': [{'parts': [{'text': prompt}]}],
        'generationConfig': {
            'temperature': 0.1,   # Low temperature for deterministic structured output
            'maxOutputTokens': 1024,
        },
    }

    if system_prompt:
        payload['systemInstruction'] = {'parts': [{'text': system_prompt}]}

    start = time.time()
    try:
        resp = requests.post(
            url,
            json=payload,
            params={'key': api_key},
            timeout=15,
        )
        latency_ms = int((time.time() - start) * 1000)
        resp.raise_for_status()
        data = resp.json()
        text = data['candidates'][0]['content']['parts'][0]['text']
        return text, latency_ms
    except requests.exceptions.Timeout:
        raise RuntimeError('Gemini API timed out after 15 seconds.')
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f'Gemini API request failed: {e}')
    except (KeyError, IndexError):
        raise RuntimeError('Unexpected Gemini API response format.')


def _extract_json(text: str) -> dict:
    """
    Extract and parse JSON from model output.
    Handles markdown code fences (```json ... ```).
    Raises ValueError if no valid JSON found.
    """
    # Strip markdown fences
    clean = re.sub(r'```(?:json)?\s*', '', text).strip().rstrip('`').strip()
    try:
        return json.loads(clean)
    except json.JSONDecodeError as e:
        raise ValueError(f'Model did not return valid JSON: {e}. Raw: {text[:200]}')


# ─── Natural Language Expense Parsing ─────────────────────────────────────────

NATURAL_SYSTEM_PROMPT = """You are an expense parsing assistant for a bill-splitting app called PaySplitter.
Your ONLY job is to extract structured expense data from a user's natural-language description.
You MUST respond with ONLY valid JSON — no preamble, no markdown, no explanation.
If you cannot parse the input with confidence, return {"error": "reason"}.

The JSON schema you must return:
{
  "description": "string — what was the expense",
  "amount_rupees": number — total amount in rupees (decimal ok, e.g. 2400.00),
  "paid_by_name": "string — who paid (as named in the input)",
  "members": ["name1", "name2", ...] — who is splitting this expense,
  "split_mode": "equal" | "custom",
  "adjustments": [{"name": "string", "adjust_rupees": number}] — reductions/additions per person (positive = add, negative = reduce),
  "date_hint": "string or null — any date mentioned, e.g. 'last night', '2024-01-15', null if absent",
  "confidence": "high" | "medium" | "low"
}

Rules:
- amount_rupees must be a positive number
- members must include the payer
- adjustments only if explicitly mentioned (e.g. "reduce Aman's share by 300")
- If confidence is "low", still return the best parse but flag it
- NEVER invent amounts or names not in the input"""

NATURAL_USER_PROMPT_TEMPLATE = """Parse this expense description:
"{input_text}"

Available group members (for name matching): {member_names}

Return ONLY the JSON object."""


def parse_natural_language_expense(input_text: str, member_names: list[str]) -> dict:
    """
    Parse a free-text expense description into structured data.
    
    Returns a dict with parsed expense fields, or raises ValueError on failure.
    The caller must show a confirmation UI before saving — never auto-save.
    """
    prompt = NATURAL_USER_PROMPT_TEMPLATE.format(
        input_text=input_text.strip(),
        member_names=', '.join(member_names) if member_names else 'unknown',
    )

    raw, latency_ms = _call_gemini(prompt, system_prompt=NATURAL_SYSTEM_PROMPT)
    result = _extract_json(raw)

    # Validate required fields exist
    if 'error' in result:
        raise ValueError(f"AI could not parse: {result['error']}")

    required = ['description', 'amount_rupees', 'paid_by_name', 'members', 'split_mode']
    missing = [f for f in required if f not in result]
    if missing:
        raise ValueError(f'AI response missing fields: {missing}')

    # Validate amount is positive
    if not isinstance(result.get('amount_rupees'), (int, float)) or result['amount_rupees'] <= 0:
        raise ValueError('AI returned an invalid amount.')

    result['_latency_ms'] = latency_ms
    return result


# ─── Bill Text Parsing ────────────────────────────────────────────────────────

BILL_SYSTEM_PROMPT = """You are a restaurant bill parsing assistant.
Your ONLY job is to extract line items and total from raw bill text.
You MUST respond with ONLY valid JSON — no preamble, no markdown, no explanation.
If you cannot parse the bill, return {"error": "reason"}.

The JSON schema you must return:
{
  "items": [
    {"name": "string", "quantity": number, "unit_price_rupees": number, "total_rupees": number}
  ],
  "subtotal_rupees": number,
  "tax_rupees": number or 0,
  "total_rupees": number,
  "restaurant_name": "string or null",
  "confidence": "high" | "medium" | "low"
}

Rules:
- All prices in rupees (decimal ok)
- total_rupees must match subtotal + tax approximately
- If an item has no quantity listed, assume 1
- NEVER invent items not present in the text"""

BILL_USER_PROMPT_TEMPLATE = """Parse this restaurant bill text:

---
{bill_text}
---

Return ONLY the JSON object."""


def parse_bill_text(bill_text: str) -> dict:
    """
    Parse raw bill/receipt text into structured line items.
    
    Returns a dict with items list and totals, or raises ValueError on failure.
    The caller must show a confirmation UI before saving.
    """
    prompt = BILL_USER_PROMPT_TEMPLATE.format(bill_text=bill_text.strip())
    raw, latency_ms = _call_gemini(prompt, system_prompt=BILL_SYSTEM_PROMPT)
    result = _extract_json(raw)

    if 'error' in result:
        raise ValueError(f"AI could not parse bill: {result['error']}")

    if 'items' not in result or 'total_rupees' not in result:
        raise ValueError('AI response missing required bill fields.')

    if not isinstance(result['total_rupees'], (int, float)) or result['total_rupees'] <= 0:
        raise ValueError('AI returned an invalid total amount.')

    result['_latency_ms'] = latency_ms
    return result