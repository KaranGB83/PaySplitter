"""
Accounts Utilities
Helper functions for authentication, token generation, and response formatting.
"""

from rest_framework_simplejwt.tokens import RefreshToken


def get_tokens_for_user(user) -> dict:
    """
    Generate JWT access and refresh tokens for a given user.
    Returns a dict with 'access' and 'refresh' keys.
    """
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }


def build_user_payload(user, tokens: dict = None) -> dict:
    """
    Build a consistent user payload for API responses.
    Optionally includes JWT tokens (e.g., after login/register).
    """
    payload = {
        'id': user.id,
        'email': user.email,
        'username': user.username,
        'full_name': user.full_name,
        'avatar_url': user.avatar_url,
    }
    if tokens:
        payload['tokens'] = tokens
    return payload