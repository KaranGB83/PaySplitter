"""Messenger Views."""
from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .controller import handle_list_messages, handle_send_message


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def messages_view(request, group_id):
    """GET: list messages. POST: send a message."""
    if request.method == 'POST':
        return handle_send_message(group_id, request.user, request.data)
    return handle_list_messages(group_id, request.user)


def messenger_page(request):
    """Render the frontend messenger SPA page."""
    return render(request, 'messenger/index.html')