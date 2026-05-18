"""
AI Bot Controller
Handles AI parsing requests: natural language and bill text.
Logs every attempt via AIParseLog. Returns structured data for frontend confirmation.
"""

import time
import logging
from rest_framework.response import Response
from rest_framework import status
from django.conf import settings

from .utils import parse_natural_language_expense, parse_bill_text
from .models import AIParseLog
from expenses.dao import get_group_members, get_group_by_id, is_group_member

logger = logging.getLogger(__name__)


def handle_parse_natural(user, data: dict) -> Response:
    """
    Parse a free-text expense description.
    Requires group_id so member names can be used for name matching.
    Returns parsed expense fields for frontend confirmation — never auto-saves.
    """
    input_text = data.get('text', '').strip()
    group_id = data.get('group_id')

    if not input_text:
        return Response({'error': 'text is required.'}, status=status.HTTP_400_BAD_REQUEST)
    if not group_id:
        return Response({'error': 'group_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member of this group.'}, status=status.HTTP_403_FORBIDDEN)

    # Get member names for context
    members = get_group_members(group_id)
    member_names = [m.user.display_name for m in members]
    member_map = {m.user.display_name: m.user.id for m in members}
    member_map.update({m.user.username: m.user.id for m in members})

    log = AIParseLog(user=user, parse_type=AIParseLog.TYPE_NATURAL, input_text=input_text)

    try:
        result = parse_natural_language_expense(input_text, member_names)
        log.raw_response = str(result)
        log.latency_ms = result.pop('_latency_ms', 0)

        # Attempt to resolve member names to user IDs
        resolved_members = []
        for name in result.get('members', []):
            uid = member_map.get(name)
            resolved_members.append({'name': name, 'user_id': uid, 'resolved': uid is not None})
        result['resolved_members'] = resolved_members

        # Resolve payer
        payer_name = result.get('paid_by_name', '')
        result['paid_by_user_id'] = member_map.get(payer_name)

        log.parsed_result = result
        log.success = True
        log.save()

        return Response({
            'parsed': result,
            'member_map': member_map,
            'warning': 'Review and confirm before saving.' if result.get('confidence') != 'high' else None,
        })

    except ValueError as e:
        log.error_message = str(e)
        log.success = False
        log.save()
        logger.warning(f'AI parse failed for user {user.id}: {e}')
        return Response({
            'error': str(e),
            'fallback': True,
            'message': 'Could not parse — please use the manual form.',
        }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

    except RuntimeError as e:
        # API down or timeout
        log.error_message = str(e)
        log.success = False
        log.save()
        logger.error(f'Gemini API error: {e}')
        return Response({
            'error': 'AI service is temporarily unavailable.',
            'fallback': True,
            'message': 'Please use the manual entry form.',
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)


def handle_parse_bill(user, data: dict) -> Response:
    """
    Parse raw bill/receipt text into structured line items.
    Returns items list for the frontend assignment UI — never auto-saves.
    """
    bill_text = data.get('text', '').strip()

    if not bill_text:
        return Response({'error': 'text is required.'}, status=status.HTTP_400_BAD_REQUEST)

    log = AIParseLog(user=user, parse_type=AIParseLog.TYPE_BILL, input_text=bill_text)

    try:
        result = parse_bill_text(bill_text)
        log.raw_response = str(result)
        log.latency_ms = result.pop('_latency_ms', 0)
        log.parsed_result = result
        log.success = True
        log.save()

        return Response({
            'parsed': result,
            'warning': 'Low confidence — please verify line items.' if result.get('confidence') == 'low' else None,
        })

    except ValueError as e:
        log.error_message = str(e)
        log.success = False
        log.save()
        return Response({
            'error': str(e),
            'fallback': True,
            'message': 'Could not parse bill — please enter manually.',
        }, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

    except RuntimeError as e:
        log.error_message = str(e)
        log.success = False
        log.save()
        return Response({
            'error': 'AI service is temporarily unavailable.',
            'fallback': True,
        }, status=status.HTTP_503_SERVICE_UNAVAILABLE)