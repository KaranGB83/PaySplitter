"""
Messenger Models
Group chat functionality — one chat thread per expense group.
All tables include created_at and updated_at.
"""

from django.db import models
from django.conf import settings
from expenses.models import Group


class Message(models.Model):
    """
    A single chat message in a group thread.
    Each expense group has exactly one chat thread (keyed by group FK).
    """

    group = models.ForeignKey(Group, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_messages',
    )
    text = models.TextField()
    # Optional: link a message to a specific expense
    linked_expense = models.ForeignKey(
        'expenses.Expense',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='messages',
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'messages'
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender} in {self.group}: {self.text[:50]}'