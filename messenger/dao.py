"""Messenger DAO."""
from .models import Message


def get_group_messages(group_id: int, limit: int = 50):
    """Return the last `limit` messages for a group, newest last."""
    return Message.objects.filter(group_id=group_id).select_related('sender').order_by('-created_at')[:limit][::-1]


def create_message(group_id: int, sender, text: str, linked_expense_id: int = None) -> Message:
    """Create and return a new chat message."""
    return Message.objects.create(
        group_id=group_id,
        sender=sender,
        text=text,
        linked_expense_id=linked_expense_id,
    )