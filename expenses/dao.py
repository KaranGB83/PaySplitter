"""
Expenses DAO (Data Access Object)
Reusable CRUD functions for Group, GroupMember, Expense, ExpenseShare.
Controllers call these — no ORM queries outside DAO or utils.
"""

from django.db import transaction
from django.db.models import Q
from typing import List, Dict, Optional
from .models import Group, GroupMember, Expense, ExpenseShare


# ─── Group ────────────────────────────────────────────────────────────────────

def create_group(owner, name: str, description: str = '', currency: str = 'INR', icon: str = '👥') -> Group:
    """Create a group and automatically add the owner as a member."""
    with transaction.atomic():
        group = Group.objects.create(
            owner=owner,
            name=name,
            description=description,
            currency=currency,
            icon=icon,
        )
        # Owner is automatically a member
        GroupMember.objects.create(group=group, user=owner)
    return group


def get_group_by_id(group_id: int) -> Optional[Group]:
    """Return a Group instance or None."""
    try:
        return Group.objects.get(pk=group_id)
    except Group.DoesNotExist:
        return None


def get_user_groups(user) -> List[Group]:
    """Return all groups the user is an active member of."""
    group_ids = GroupMember.objects.filter(user=user, is_active=True).values_list('group_id', flat=True)
    return Group.objects.filter(pk__in=group_ids).select_related('owner')


def is_group_member(group_id: int, user) -> bool:
    """Return True if user is an active member of the group."""
    return GroupMember.objects.filter(group_id=group_id, user=user, is_active=True).exists()


def add_group_member(group: Group, user) -> GroupMember:
    """Add a user to a group. Re-activates if previously removed."""
    member, created = GroupMember.objects.get_or_create(group=group, user=user)
    if not member.is_active:
        member.is_active = True
        member.save()
    return member


def remove_group_member(group: Group, user) -> bool:
    """Soft-remove a user from a group."""
    updated = GroupMember.objects.filter(group=group, user=user).update(is_active=False)
    return updated > 0


def get_group_members(group_id: int) -> List[GroupMember]:
    """Return active memberships for a group, with user data prefetched."""
    return GroupMember.objects.filter(
        group_id=group_id, is_active=True
    ).select_related('user').order_by('joined_at')


# ─── Expense ──────────────────────────────────────────────────────────────────

def create_expense(group: Group, paid_by, description: str, amount_paise: int,
                   currency: str, split_mode: str, date, notes: str = '',
                   ai_parsed: bool = False, shares: Dict[int, int] = None) -> Expense:
    """
    Create an Expense and its ExpenseShare rows atomically.
    shares: {user_id: amount_paise}.
    Raises ValueError if shares don't sum to amount_paise.
    """
    if shares is None:
        shares = {}

    share_total = sum(shares.values())
    if share_total != amount_paise:
        raise ValueError(
            f'Shares sum to {share_total} paise; expense is {amount_paise} paise.'
        )

    with transaction.atomic():
        expense = Expense.objects.create(
            group=group,
            paid_by=paid_by,
            description=description,
            amount_paise=amount_paise,
            currency=currency,
            split_mode=split_mode,
            date=date,
            notes=notes,
            ai_parsed=ai_parsed,
        )
        share_objs = [
            ExpenseShare(expense=expense, user_id=uid, amount_paise=amt)
            for uid, amt in shares.items()
        ]
        ExpenseShare.objects.bulk_create(share_objs)

    return expense


def get_expense_by_id(expense_id: int) -> Optional[Expense]:
    """Return an Expense with shares and payer prefetched."""
    try:
        return Expense.objects.select_related('paid_by', 'group').prefetch_related('shares__user').get(pk=expense_id)
    except Expense.DoesNotExist:
        return None


def get_group_expenses(group_id: int, paid_by_id: int = None,
                       date_from=None, date_to=None, search: str = '') -> List[Expense]:
    """
    Return expenses for a group with optional filters:
    - paid_by_id: filter by payer
    - date_from / date_to: date range
    - search: description substring match
    """
    qs = Expense.objects.filter(group_id=group_id).select_related('paid_by').prefetch_related('shares__user')
    if paid_by_id:
        qs = qs.filter(paid_by_id=paid_by_id)
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)
    if search:
        qs = qs.filter(description__icontains=search)
    return qs.order_by('-date', '-created_at')


def delete_expense(expense_id: int) -> bool:
    """Delete an expense and its shares (CASCADE). Returns True on success."""
    deleted, _ = Expense.objects.filter(pk=expense_id).delete()
    return deleted > 0