"""
Accounts Controller
Business logic layer between views and DAO.
Each function handles one use-case and returns a DRF Response.
"""

from rest_framework.response import Response
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .schema import RegisterSchema, LoginSchema, UserSchema, UserUpdateSchema
from .dao import search_users
from .utils import get_tokens_for_user, build_user_payload


def handle_register(data: dict) -> Response:
    """
    Validate registration data, create user, issue JWT tokens.
    Returns 201 on success, 400 on validation errors.
    """
    serializer = RegisterSchema(data=data)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    user = serializer.save()
    tokens = get_tokens_for_user(user)
    payload = build_user_payload(user, tokens)
    return Response({'message': 'Account created successfully.', 'user': payload}, status=status.HTTP_201_CREATED)


def handle_login(data: dict) -> Response:
    """
    Validate credentials and return JWT tokens.
    Returns 200 + tokens, or 400 on bad credentials.
    """
    serializer = LoginSchema(data=data)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    user = serializer.validated_data['user']
    tokens = get_tokens_for_user(user)
    payload = build_user_payload(user, tokens)
    return Response({'message': 'Login successful.', 'user': payload}, status=status.HTTP_200_OK)


def handle_logout(data: dict) -> Response:
    """
    Blacklist the provided refresh token.
    Returns 200 on success, 400 if token is invalid.
    """
    refresh_token = data.get('refresh')
    if not refresh_token:
        return Response({'error': 'Refresh token required.'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        token = RefreshToken(refresh_token)
        token.blacklist()
        return Response({'message': 'Logged out successfully.'}, status=status.HTTP_200_OK)
    except TokenError:
        return Response({'error': 'Invalid or expired token.'}, status=status.HTTP_400_BAD_REQUEST)


def handle_get_profile(user) -> Response:
    """Return the current user's profile data."""
    serializer = UserSchema(user)
    return Response({'user': serializer.data}, status=status.HTTP_200_OK)


def handle_update_profile(user, data: dict) -> Response:
    """
    Partially update profile fields.
    Returns updated user or validation errors.
    """
    serializer = UserUpdateSchema(user, data=data, partial=True)
    if not serializer.is_valid():
        return Response({'errors': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    return Response({'message': 'Profile updated.', 'user': UserSchema(user).data}, status=status.HTTP_200_OK)


def handle_search_users(query: str, exclude_user=None) -> Response:
    """
    Search users by username or email.
    Excludes the requesting user from results.
    """
    if len(query) < 2:
        return Response({'users': []}, status=status.HTTP_200_OK)
    qs = search_users(query)
    if exclude_user:
        qs = qs.exclude(pk=exclude_user.pk)
    serializer = UserSchema(qs[:10], many=True)
    return Response({'users': serializer.data}, status=status.HTTP_200_OK)