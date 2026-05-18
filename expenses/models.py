"""
Expenses Models
Core data models: Group, GroupMember, Expense, ExpenseShare, Settlement.
Money is always stored in PAISE (integer) — never float.
All tables include created_at and updated_at.
"""

from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError


class Group(models.Model):
    """
    A named group (trip, flat, dinner) where shared expenses are tracked.
    One user is the owner/admin who can manage the group.
    """

    name = models.CharField(max_length=128)
    description = models.TextField(blank=True)
    currency = models.CharField(max_length=3, default='INR')
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='owned_groups',
    )
    # Emoji avatar for the group
    icon = models.CharField(max_length=8, default='👥')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'groups'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        """Return the number of active members in this group."""
        return self.memberships.filter(is_active=True).count()


class GroupMember(models.Model):
    """
    Membership table linking Users to Groups.
    Soft-delete via is_active so history is preserved.
    """

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='group_memberships',
    )
    is_active = models.BooleanField(default=True)
    joined_at = models.DateTimeField(auto_now_add=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'group_members'
        unique_together = ('group', 'user')

    def __str__(self):
        return f'{self.user.username} in {self.group.name}'


class Expense(models.Model):
    """
    An expense paid by one member and split among multiple members.
    amount_paise: total amount in smallest currency unit (paise for INR).
    Never use float for money — everything is integer arithmetic.
    """

    SPLIT_EQUAL = 'equal'
    SPLIT_SUBSET = 'subset'
    SPLIT_CUSTOM = 'custom'
    SPLIT_WEIGHT = 'weight'

    SPLIT_MODES = [
        (SPLIT_EQUAL, 'Equal among all'),
        (SPLIT_SUBSET, 'Equal among subset'),
        (SPLIT_CUSTOM, 'Custom amounts'),
        (SPLIT_WEIGHT, 'By share weights'),
    ]

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='expenses')
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='expenses_paid',
    )
    description = models.CharField(max_length=256)
    # Store in PAISE (integer). E.g. ₹2400 = 240000 paise.
    amount_paise = models.BigIntegerField(help_text='Amount in paise (1 INR = 100 paise)')
    currency = models.CharField(max_length=3, default='INR')
    split_mode = models.CharField(max_length=16, choices=SPLIT_MODES, default=SPLIT_EQUAL)
    date = models.DateField()
    notes = models.TextField(blank=True)
    # Track if this was entered via AI parsing
    ai_parsed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'expenses'
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f'{self.description} — {self.amount_display}'

    @property
    def amount_display(self):
        """Return formatted amount string (e.g. '₹2,400.00')."""
        rupees = self.amount_paise / 100
        return f'₹{rupees:,.2f}'

    @property
    def amount_rupees(self):
        """Return amount as a Decimal-safe string (no float arithmetic)."""
        from decimal import Decimal
        return Decimal(self.amount_paise) / Decimal(100)

    def validate_splits(self):
        """
        Ensure all ExpenseShare amounts sum exactly to the total.
        Raises ValidationError if they don't.
        """
        total = sum(s.amount_paise for s in self.shares.all())
        if total != self.amount_paise:
            raise ValidationError(
                f'Splits sum to {total} paise but expense is {self.amount_paise} paise.'
            )


class ExpenseShare(models.Model):
    """
    One row per person per expense — records how much each member owes.
    amount_paise must sum to the parent Expense's amount_paise.
    """

    expense = models.ForeignKey(Expense, on_delete=models.CASCADE, related_name='shares')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='expense_shares',
    )
    # Amount this user owes for this expense (in paise)
    amount_paise = models.BigIntegerField()
    # Raw weight or percentage — stored for auditing, actual amount is in amount_paise
    weight = models.DecimalField(max_digits=10, decimal_places=4, default=1)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'expense_shares'
        unique_together = ('expense', 'user')

    def __str__(self):
        rupees = self.amount_paise / 100
        return f'{self.user.username} owes ₹{rupees:,.2f} for {self.expense.description}'