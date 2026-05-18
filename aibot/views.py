"""
AI Bot Views
HTTP layer for AI parsing endpoints.
"""

from django.shortcuts import render
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from .controller import handle_parse_natural, handle_parse_bill


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def parse_natural_view(request):
    """
    POST /api/ai/parse/natural/
    Body: {text: str, group_id: int}
    Returns parsed expense structure for confirmation.
    """
    return handle_parse_natural(request.user, request.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def parse_bill_view(request):
    """
    POST /api/ai/parse/bill/
    Body: {text: str}
    Returns parsed line items for assignment UI.
    """
    return handle_parse_bill(request.user, request.data)


def aibot_page(request):
    """Render the frontend AI bot SPA page."""
    return render(request, 'aibot/index.html')