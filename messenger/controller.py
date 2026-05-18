"""Messenger Controller."""
from rest_framework.response import Response
from rest_framework import status
from .schema import MessageSchema, MessageCreateSchema
from .dao import get_group_messages, create_message
from expenses.dao import is_group_member


def handle_list_messages(group_id: int, user) -> Response:
    """Return chat messages for a group the user belongs to."""
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)
    messages = get_group_messages(group_id)
    return Response({'messages': MessageSchema(messages, many=True).data})


def handle_send_message(group_id: int, user, data: dict) -> Response:
    """Send a message to a group chat."""
    if not is_group_member(group_id, user):
        return Response({'error': 'Not a member.'}, status=status.HTTP_403_FORBIDDEN)
    schema = MessageCreateSchema(data=data)
    if not schema.is_valid():
        return Response({'errors': schema.errors}, status=status.HTTP_400_BAD_REQUEST)
    msg = create_message(
        group_id=group_id,
        sender=user,
        text=schema.validated_data['text'],
        linked_expense_id=schema.validated_data.get('linked_expense'),
    )
    return Response({'message': MessageSchema(msg).data}, status=status.HTTP_201_CREATED)