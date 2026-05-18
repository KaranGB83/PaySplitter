"""
Expenses Utilities
Core algorithmic logic:
  - Split calculation (equal, subset, custom, weight)
  - Balance computation per group
  - Settle-up minimisation (minimum transactions to clear all debts)
Money always in PAISE (integer). Never float.
"""

from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict
from typing import List, Dict, Tuple


# ─── Split Calculation ────────────────────────────────────────────────────────

def calculate_equal_split(total_paise: int, member_ids: List[int]) -> Dict[int, int]:
    """
    Split total_paise equally among member_ids.
    Remainder paise (from integer division) goes to the first member.
    Returns {user_id: amount_paise}.
    """
    n = len(member_ids)
    if n == 0:
        return {}
    base = total_paise // n
    remainder = total_paise % n
    result = {uid: base for uid in member_ids}
    # Distribute remainder to first member — deterministic
    result[member_ids[0]] += remainder
    return result


def calculate_weight_split(total_paise: int, weights: Dict[int, Decimal]) -> Dict[int, int]:
    """
    Split by proportional weights. E.g. weights={1: 2, 2: 1} → user 1 pays 2/3.
    Remainder paise assigned to the largest-share member.
    Returns {user_id: amount_paise}.
    """
    total_weight = sum(weights.values())
    if total_weight == 0:
        raise ValueError('Total weight cannot be zero.')
    result = {}
    allocated = 0
    sorted_users = sorted(weights.keys(), key=lambda u: -weights[u])
    for uid in sorted_users:
        share = int((Decimal(weights[uid]) / total_weight * total_paise).to_integral_value(ROUND_HALF_UP))
        result[uid] = share
        allocated += share
    # Correct rounding drift on the largest-weight user
    diff = total_paise - allocated
    if diff != 0:
        result[sorted_users[0]] += diff
    return result


def calculate_custom_split(total_paise: int, amounts: Dict[int, int]) -> Dict[int, int]:
    """
    Validate and return a custom split.
    Raises ValueError if amounts don't sum to total_paise.
    Returns {user_id: amount_paise}.
    """
    summed = sum(amounts.values())
    if summed != total_paise:
        raise ValueError(
            f'Custom split sums to {summed} paise but expense total is {total_paise} paise.'
        )
    return amounts


def compute_splits(total_paise: int, split_mode: str, all_member_ids: List[int],
                   subset_ids: List[int] = None, custom_amounts: Dict[int, int] = None,
                   weights: Dict[int, Decimal] = None) -> Dict[int, int]:
    """
    Dispatcher: compute splits based on split_mode.
    Returns {user_id: amount_paise}.
    """
    if split_mode == 'equal':
        return calculate_equal_split(total_paise, all_member_ids)
    elif split_mode == 'subset':
        if not subset_ids:
            raise ValueError('subset_ids required for subset split.')
        return calculate_equal_split(total_paise, subset_ids)
    elif split_mode == 'custom':
        if not custom_amounts:
            raise ValueError('custom_amounts required for custom split.')
        return calculate_custom_split(total_paise, custom_amounts)
    elif split_mode == 'weight':
        if not weights:
            raise ValueError('weights required for weight split.')
        return calculate_weight_split(total_paise, weights)
    else:
        raise ValueError(f'Unknown split_mode: {split_mode}')


# ─── Balance Computation ──────────────────────────────────────────────────────

def compute_group_balances(expenses) -> Dict[int, Dict[int, int]]:
    """
    Compute net balances for all members of a group from a queryset of Expense objects.
    Returns a dict of {user_id: net_paise} where positive = owed money, negative = owes money.
    """
    # net[user_id] = total_paid - total_owed (in paise)
    net: Dict[int, int] = defaultdict(int)

    for expense in expenses.prefetch_related('shares', 'paid_by'):
        paid_by_id = expense.paid_by_id
        # Payer gets credited the full amount
        net[paid_by_id] += expense.amount_paise
        # Each participant is debited their share
        for share in expense.shares.all():
            net[share.user_id] -= share.amount_paise

    return dict(net)


def compute_pairwise_balances(expenses) -> Dict[Tuple[int, int], int]:
    """
    Compute pairwise balances: for each (ower, owed) pair, how many paise does ower owe owed?
    Returns {(ower_id, owed_id): amount_paise}.
    Only positive values — negative means flow reversed.
    """
    pairwise: Dict[Tuple[int, int], int] = defaultdict(int)

    for expense in expenses.prefetch_related('shares'):
        paid_by_id = expense.paid_by_id
        for share in expense.shares.all():
            if share.user_id == paid_by_id:
                continue  # Payer's own share — skip
            # share.user_id owes paid_by_id this amount
            pairwise[(share.user_id, paid_by_id)] += share.amount_paise

    # Simplify pairwise: net out A→B vs B→A
    simplified = {}
    seen = set()
    for (a, b), amount in pairwise.items():
        if (a, b) in seen or (b, a) in seen:
            continue
        seen.add((a, b))
        reverse = pairwise.get((b, a), 0)
        net = amount - reverse
        if net > 0:
            simplified[(a, b)] = net
        elif net < 0:
            simplified[(b, a)] = -net
    return simplified


# ─── Settle-Up Minimisation ───────────────────────────────────────────────────

def minimise_transactions(net_balances: Dict[int, int]) -> List[Dict]:
    """
    Given a dict of {user_id: net_paise} (positive=owed, negative=owes),
    compute the minimum number of transactions to settle all debts.

    Algorithm: Greedy on debt graph.
    - Separate users into creditors (net > 0) and debtors (net < 0).
    - Repeatedly match the largest debtor with the largest creditor.
    - This produces at most (n-1) transactions and is optimal for the common case.

    Returns a list of {from_id, to_id, amount_paise} dicts.
    """
    # Filter out zero balances
    balances = {uid: amt for uid, amt in net_balances.items() if amt != 0}

    creditors = sorted([(amt, uid) for uid, amt in balances.items() if amt > 0], reverse=True)
    debtors = sorted([(-amt, uid) for uid, amt in balances.items() if amt < 0], reverse=True)

    transactions = []

    i, j = 0, 0
    while i < len(creditors) and j < len(debtors):
        credit_amt, creditor_id = creditors[i]
        debt_amt, debtor_id = debtors[j]

        # The settled amount is the min of what's owed and what's due
        settled = min(credit_amt, debt_amt)
        transactions.append({
            'from_id': debtor_id,
            'to_id': creditor_id,
            'amount_paise': settled,
        })

        creditors[i] = (credit_amt - settled, creditor_id)
        debtors[j] = (debt_amt - settled, debtor_id)

        if creditors[i][0] == 0:
            i += 1
        if debtors[j][0] == 0:
            j += 1

    return transactions


def rupees_to_paise(rupees) -> int:
    """Convert a rupee value (string or Decimal) to integer paise. Safe — no float."""
    return int(Decimal(str(rupees)) * 100)


def paise_to_rupees_str(paise: int) -> str:
    """Convert integer paise to a formatted rupee string (e.g. '₹2,400.00')."""
    rupees = Decimal(paise) / 100
    return f'₹{rupees:,.2f}'