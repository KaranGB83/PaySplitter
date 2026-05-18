"""
Accounts DAO (Data Access Object)
Reusable CRUD functions for the User model.
Controllers and views call these instead of hitting the ORM directly.
"""

from django.contrib.auth import get_user_model

User = get_user_model()


def get_user_by_id(user_id: int):
    """Return a User instance by primary key, or None if not found."""
    try:
        return User.objects.get(pk=user_id)
    except User.DoesNotExist:
        return None


def get_user_by_email(email: str):
    """Return a User instance by email address, or None."""
    try:
        return User.objects.get(email=email)
    except User.DoesNotExist:
        return None


def get_user_by_username(username: str):
    """Return a User instance by username, or None."""
    try:
        return User.objects.get(username=username)
    except User.DoesNotExist:
        return None


def list_users():
    """Return queryset of all active users."""
    return User.objects.filter(is_active=True).order_by('username')


def search_users(query: str):
    """Search users by username or email — used for adding group members."""
    return User.objects.filter(
        is_active=True
    ).filter(
        username__icontains=query
    ) | User.objects.filter(
        email__icontains=query
    )


def update_user(user, **fields):
    """
    Update allowed fields on a User instance.
    Saves and returns the updated instance.
    """
    allowed = {'full_name', 'avatar_url', 'username'}
    for key, value in fields.items():
        if key in allowed:
            setattr(user, key, value)
    user.save()
    return user


def deactivate_user(user_id: int) -> bool:
    """Soft-delete a user by setting is_active=False. Returns True on success."""
    updated = User.objects.filter(pk=user_id).update(is_active=False)
    return updated > 0