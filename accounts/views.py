"""
Accounts Views
Handle HTTP logic — parse request, call controller, return JsonResponse.
"""

from django.shortcuts import render
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import api_view, permission_classes

from .controller import (
    handle_register, handle_login, handle_logout,
    handle_get_profile, handle_update_profile, handle_search_users,
)


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    return handle_register(request.data)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    return handle_login(request.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    return handle_logout(request.data)


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    if request.method == 'GET':
        return handle_get_profile(request.user)
    return handle_update_profile(request.user, request.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_users_view(request):
    query = request.GET.get('q', '').strip()
    return handle_search_users(query, exclude_user=request.user)


def accounts_page(request):
    return render(request, 'accounts/index.html')