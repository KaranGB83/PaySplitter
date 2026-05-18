"""Expenses URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    # Frontend page
    path('', views.expenses_page, name='expenses_page'),

    # Groups
    path('groups/', views.groups_view, name='groups'),
    path('groups/<int:group_id>/', views.group_detail_view, name='group-detail'),
    path('groups/<int:group_id>/members/', views.group_members_view, name='group-members'),
    path('groups/<int:group_id>/members/<int:user_id>/', views.group_member_remove_view, name='group-member-remove'),
    # Expenses
    path('groups/<int:group_id>/expenses/', views.expenses_view, name='expenses'),
    path('expenses/<int:expense_id>/', views.expense_delete_view, name='expense-delete'),
    # Balances & settle-up
    path('groups/<int:group_id>/balances/', views.balances_view, name='balances'),
    # Export
    path('groups/<int:group_id>/export/csv/', views.export_csv_view, name='export-csv'),
]