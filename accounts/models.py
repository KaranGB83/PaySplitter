"""
Accounts Models
Custom User model and any account-related models.
All tables include created_at and updated_at timestamps.
"""

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager for the User model, supports email-based auth."""

    def create_user(self, email, username, password=None, **extra_fields):
        """Create and return a regular user with hashed password."""
        if not email:
            raise ValueError('Email is required')
        email = self.normalize_email(email)
        user = self.model(email=email, username=username, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username, password=None, **extra_fields):
        """Create and return a superuser."""
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(email, username, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """
    Custom User model using email as the unique identifier.
    Designed for real auth — JWT tokens issued on login.
    """

    email = models.EmailField(unique=True)
    username = models.CharField(max_length=64, unique=True)
    full_name = models.CharField(max_length=128, blank=True)
    avatar_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    # Audit timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    class Meta:
        db_table = 'users'
        ordering = ['username']

    def __str__(self):
        return f'{self.username} <{self.email}>'

    @property
    def display_name(self):
        """Return full_name if set, else username."""
        return self.full_name or self.username