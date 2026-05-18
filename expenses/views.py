"""
Expenses Views
HTTP layer — parse requests, enforce auth, call controllers.
"""

from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .controller import (
    handle_create_group, handle_list_groups, handle_get_group,
    handle_add_member, handle_remove_member, handle_get_members,
    handle_create_expense, handle_list_expenses, handle_delete_expense,
    handle_get_balances, handle_export_csv,
)


# ─── Group Views ──────────────────────────────────────────────────────────────

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def groups_view(request):
    """GET: list user's groups. POST: create a new group."""
    if request.method == 'POST':
        return handle_create_group(request.user, request.data)
    return handle_list_groups(request.user)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def group_detail_view(request, group_id):
    """GET: return group details."""
    return handle_get_group(group_id, request.user)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def group_members_view(request, group_id):
    """GET: list members. POST: add a member (owner only)."""
    if request.method == 'POST':
        return handle_add_member(group_id, request.user, request.data)
    return handle_get_members(group_id, request.user)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def group_member_remove_view(request, group_id, user_id):
    """DELETE: remove a member from the group."""
    return handle_remove_member(group_id, request.user, user_id)


# ─── Expense Views ────────────────────────────────────────────────────────────

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def expenses_view(request, group_id):
    """GET: list expenses (filterable). POST: create expense."""
    if request.method == 'POST':
        return handle_create_expense(group_id, request.user, request.data)
    return handle_list_expenses(group_id, request.user, request.GET)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def expense_delete_view(request, expense_id):
    """DELETE: remove an expense."""
    return handle_delete_expense(expense_id, request.user)


# ─── Balances & Settle-Up ─────────────────────────────────────────────────────

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def balances_view(request, group_id):
    """GET: return balances and minimum settle-up transactions."""
    return handle_get_balances(group_id, request.user)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def export_csv_view(request, group_id):
    """GET: download group ledger as CSV."""
    return handle_export_csv(group_id, request.user)

from django.shortcuts import render
from django.contrib.auth.decorators import login_required

@login_required(login_url='/accounts/login/')
def expenses_page(request):
    return render(request, 'expenses/index.html')