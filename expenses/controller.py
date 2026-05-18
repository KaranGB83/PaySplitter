"""
Expenses Controller
Business logic for groups, expenses, balances, and settle-up.
All controllers return DRF Response objects.
"""

from decimal import Decimal
from django.contrib.auth import get_user_model
from rest_framework.response import Response
from rest_framework import status
import csv
import io

from .schema import (
    GroupSchema, GroupCreateSchema, GroupMemberSchema,
    ExpenseSchema, ExpenseCreateSchema,
)
from .dao import (
    create_group, get_group_by_id, get_user_groups, is_group_member,
    add_group_member, remove_group_member, get_group_members,
    create_expense, get_expense_by_id, get_group_expenses, delete_expense,
)
from .utils import (
    compute_splits, compute_group_balances, minimise_transactions, paise_to_rupees_str,
)

User = get_user_model()


# ─── Groups ───────────────────────────────────────────────────────────────────

def handle_create_group(user, data: dict) -> Response:
    """Create a new group with the current user as owner."""
    schema = GroupCreateSchema(data=data)
    if not schema.is_valid():
        return Response({'errors': schema.errors}, status=status.HTTP_400_BAD_REQUEST)
    group = create_group(
        owner=user,
        name=schema.validated_data['name'],
        description=schema.validated_data.get('description', ''),
        currency=schema.validated_data.get('currency', 'INR'),
        icon=schema.validated_data.get('icon', '👥'),
    )
    return Response({'group': GroupSchema(group).data}, status=status.HTTP_201_CREATED)


def handle_list_groups(user) -> Response:
    """Return all groups the user belongs to."""
    groups = get_user_groups(user)
    return Response({'groups': GroupSchema(groups, many=True).data})


def handle_get_group(group_id: int, user) -> Response:
    """Return group details if user is a member."""
    group = get_group_by_id(group_id)
    if not group:
        return Response({'error': 'Group not found.'}, status=status.HTTP_404_NOT_FOUND)
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member of this group.'}, status=status.HTTP_403_FORBIDDEN)
    return Response({'group': GroupSchema(group).data})


def handle_add_member(group_id: int, user, data: dict) -> Response:
    """Add a user to a group. Only group owner can add members."""
    group = get_group_by_id(group_id)
    if not group:
        return Response({'error': 'Group not found.'}, status=status.HTTP_404_NOT_FOUND)
    if group.owner != user:
        return Response({'error': 'Only the group owner can add members.'}, status=status.HTTP_403_FORBIDDEN)
    user_id = data.get('user_id')
    if not user_id:
        return Response({'error': 'user_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        new_member = User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
    membership = add_group_member(group, new_member)
    return Response({'member': GroupMemberSchema(membership).data}, status=status.HTTP_201_CREATED)


def handle_remove_member(group_id: int, user, member_user_id: int) -> Response:
    """Remove a member from a group."""
    group = get_group_by_id(group_id)
    if not group:
        return Response({'error': 'Group not found.'}, status=status.HTTP_404_NOT_FOUND)
    if group.owner != user:
        return Response({'error': 'Only the group owner can remove members.'}, status=status.HTTP_403_FORBIDDEN)
    try:
        target = User.objects.get(pk=member_user_id)
    except User.DoesNotExist:
        return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)
    remove_group_member(group, target)
    return Response({'message': 'Member removed.'})


def handle_get_members(group_id: int, user) -> Response:
    """Return the member list for a group."""
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)
    members = get_group_members(group_id)
    return Response({'members': GroupMemberSchema(members, many=True).data})


# ─── Expenses ─────────────────────────────────────────────────────────────────

def handle_create_expense(group_id: int, user, data: dict) -> Response:
    """Validate and create an expense with computed shares."""
    group = get_group_by_id(group_id)
    if not group:
        return Response({'error': 'Group not found.'}, status=status.HTTP_404_NOT_FOUND)
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member of this group.'}, status=status.HTTP_403_FORBIDDEN)

    schema = ExpenseCreateSchema(data=data)
    if not schema.is_valid():
        return Response({'errors': schema.errors}, status=status.HTTP_400_BAD_REQUEST)

    vd = schema.validated_data
    total_paise = vd['amount_paise']
    split_mode = vd['split_mode']
    member_ids = list(get_group_members(group_id).values_list('user_id', flat=True))

    # Compute shares based on split mode
    try:
        if split_mode == 'equal':
            shares = compute_splits(total_paise, 'equal', member_ids)
        elif split_mode == 'subset':
            shares = compute_splits(total_paise, 'subset', member_ids, subset_ids=vd.get('subset_ids', []))
        elif split_mode == 'custom':
            raw = {s['user_id']: s['amount_paise'] for s in vd.get('shares', [])}
            shares = compute_splits(total_paise, 'custom', member_ids, custom_amounts=raw)
        elif split_mode == 'weight':
            raw_weights = {int(k): Decimal(str(v)) for k, v in vd.get('weights', {}).items()}
            shares = compute_splits(total_paise, 'weight', member_ids, weights=raw_weights)
        else:
            return Response({'error': 'Invalid split_mode.'}, status=status.HTTP_400_BAD_REQUEST)
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    try:
        expense = create_expense(
            group=group,
            paid_by=user,
            description=vd['description'],
            amount_paise=total_paise,
            currency=vd.get('currency', 'INR'),
            split_mode=split_mode,
            date=vd['date'],
            notes=vd.get('notes', ''),
            ai_parsed=vd.get('ai_parsed', False),
            shares=shares,
        )
    except ValueError as e:
        return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    return Response({'expense': ExpenseSchema(expense).data}, status=status.HTTP_201_CREATED)


def handle_list_expenses(group_id: int, user, params: dict) -> Response:
    """Return filtered expense list for a group."""
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)
    expenses = get_group_expenses(
        group_id=group_id,
        paid_by_id=params.get('paid_by'),
        date_from=params.get('date_from'),
        date_to=params.get('date_to'),
        search=params.get('search', ''),
    )
    return Response({'expenses': ExpenseSchema(expenses, many=True).data})


def handle_delete_expense(expense_id: int, user) -> Response:
    """Delete an expense — only the payer or group owner can delete."""
    expense = get_expense_by_id(expense_id)
    if not expense:
        return Response({'error': 'Expense not found.'}, status=status.HTTP_404_NOT_FOUND)
    if expense.paid_by != user and expense.group.owner != user:
        return Response({'error': 'Not authorised to delete this expense.'}, status=status.HTTP_403_FORBIDDEN)
    delete_expense(expense_id)
    return Response({'message': 'Expense deleted.'})


# ─── Balances & Settle-Up ─────────────────────────────────────────────────────

def handle_get_balances(group_id: int, user) -> Response:
    """
    Return per-user net balance and the minimum settlement transactions.
    Positive balance = others owe this user. Negative = this user owes others.
    """
    group = get_group_by_id(group_id)
    if not group:
        return Response({'error': 'Group not found.'}, status=status.HTTP_404_NOT_FOUND)
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)

    expenses = get_group_expenses(group_id)
    net_balances = compute_group_balances(expenses)
    transactions = minimise_transactions(net_balances)

    # Enrich with user objects for the response
    all_user_ids = set(net_balances.keys()) | {t['from_id'] for t in transactions} | {t['to_id'] for t in transactions}
    users_map = {u.id: u for u in User.objects.filter(pk__in=all_user_ids)}

    balances_out = []
    for uid, net in net_balances.items():
        u = users_map.get(uid)
        if u:
            balances_out.append({
                'user': {'id': u.id, 'username': u.username, 'full_name': u.full_name},
                'net_paise': net,
                'net_display': paise_to_rupees_str(abs(net)),
                'is_owed': net > 0,
            })

    transactions_out = []
    for t in transactions:
        frm = users_map.get(t['from_id'])
        to = users_map.get(t['to_id'])
        if frm and to:
            transactions_out.append({
                'from': {'id': frm.id, 'username': frm.username, 'full_name': frm.full_name},
                'to': {'id': to.id, 'username': to.username, 'full_name': to.full_name},
                'amount_paise': t['amount_paise'],
                'amount_display': paise_to_rupees_str(t['amount_paise']),
            })

    return Response({
        'balances': balances_out,
        'settle_up': transactions_out,
    })


def handle_export_csv(group_id: int, user):
    """Export group expenses as CSV. Returns raw CSV string."""
    from django.http import HttpResponse
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)
    group = get_group_by_id(group_id)
    expenses = get_group_expenses(group_id)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['Date', 'Description', 'Paid By', 'Amount (₹)', 'Split Mode', 'Notes'])
    for exp in expenses:
        writer.writerow([
            exp.date,
            exp.description,
            exp.paid_by.username,
            str(exp.amount_rupees),
            exp.split_mode,
            exp.notes,
        ])

    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{group.name}_ledger.csv"'
    return response