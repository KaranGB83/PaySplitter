"""
Expenses Schemas (Serializers)
Input validation and output serialization for group and expense endpoints.
"""

from rest_framework import serializers
from django.utils import timezone
from decimal import Decimal
from .models import Group, GroupMember, Expense, ExpenseShare
from accounts.schema import UserSchema


class GroupSchema(serializers.ModelSerializer):
    """Serializer for Group — includes member count."""

    member_count = serializers.ReadOnlyField()
    owner = UserSchema(read_only=True)

    class Meta:
        model = Group
        fields = ['id', 'name', 'description', 'currency', 'icon', 'owner', 'member_count', 'created_at']
        read_only_fields = ['id', 'owner', 'created_at']


class GroupCreateSchema(serializers.ModelSerializer):
    """Schema for creating a new group."""

    class Meta:
        model = Group
        fields = ['name', 'description', 'currency', 'icon']


class GroupMemberSchema(serializers.ModelSerializer):
    """Serializer for a group membership — includes user details."""

    user = UserSchema(read_only=True)

    class Meta:
        model = GroupMember
        fields = ['id', 'user', 'is_active', 'joined_at']


class ExpenseShareInputSchema(serializers.Serializer):
    """Input for a single share — user ID and their amount in paise."""

    user_id = serializers.IntegerField()
    amount_paise = serializers.IntegerField(min_value=0)


class ExpenseCreateSchema(serializers.Serializer):
    """
    Full validation schema for creating an expense.
    amount_paise must be positive. split_mode determines how shares are interpreted.
    """

    description = serializers.CharField(max_length=256)
    amount_paise = serializers.IntegerField(min_value=1)
    currency = serializers.CharField(max_length=3, default='INR')
    split_mode = serializers.ChoiceField(choices=['equal', 'subset', 'custom', 'weight'])
    date = serializers.DateField()
    notes = serializers.CharField(required=False, allow_blank=True, default='')
    ai_parsed = serializers.BooleanField(required=False, default=False)

    # For subset / custom / weight splits — list of {user_id, amount_paise}
    shares = ExpenseShareInputSchema(many=True, required=False, default=list)
    # For subset split — member IDs to split among
    subset_ids = serializers.ListField(child=serializers.IntegerField(), required=False, default=list)
    # For weight split — {user_id: weight}
    weights = serializers.DictField(child=serializers.DecimalField(max_digits=10, decimal_places=4),
                                    required=False, default=dict)


class ExpenseShareSchema(serializers.ModelSerializer):
    """Output serializer for an expense share."""

    user = UserSchema(read_only=True)

    class Meta:
        model = ExpenseShare
        fields = ['id', 'user', 'amount_paise', 'weight']


class ExpenseSchema(serializers.ModelSerializer):
    """Full output serializer for an expense with shares and payer info."""

    paid_by = UserSchema(read_only=True)
    shares = ExpenseShareSchema(many=True, read_only=True)
    amount_display = serializers.ReadOnlyField()

    class Meta:
        model = Expense
        fields = [
            'id', 'group', 'paid_by', 'description', 'amount_paise', 'amount_display',
            'currency', 'split_mode', 'date', 'notes', 'ai_parsed', 'shares', 'created_at',
        ]
        read_only_fields = ['id', 'group', 'paid_by', 'created_at']