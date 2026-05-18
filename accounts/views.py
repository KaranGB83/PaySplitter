"""
Accounts Views
Handle HTTP logic — parse request, call controller, return JsonResponse.
All views that need auth use IsAuthenticated from DRF.
"""

from django.shortcuts import render
from django.http import JsonResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt

from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework import status

from .controller import (
    handle_register,
    handle_login,
    handle_logout,
    handle_get_profile,
    handle_update_profile,
    handle_search_users,
)


@api_view(['POST'])
@permission_classes([AllowAny])
def register_view(request):
    """Register a new user account. Returns user data + JWT tokens."""
    return handle_register(request.data)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """Authenticate a user. Returns JWT access + refresh tokens."""
    return handle_login(request.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """Blacklist the refresh token to log out the user."""
    return handle_logout(request.data)


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """GET: return current user's profile. PUT: update profile fields."""
    if request.method == 'GET':
        return handle_get_profile(request.user)
    return handle_update_profile(request.user, request.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_users_view(request):
    """Search users by username/email — for adding group members."""
    query = request.GET.get('q', '').strip()
    return handle_search_users(query, exclude_user=request.user)


def accounts_page(request):
    """Render the frontend accounts SPA page."""
    return render(request, 'accounts/index.html')