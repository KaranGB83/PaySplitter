"""
Accounts Schemas (Serializers)
Input validation and output serialization for user/auth endpoints.
"""

from rest_framework import serializers
from django.contrib.auth import authenticate
from .models import User


class RegisterSchema(serializers.ModelSerializer):
    """Schema for user registration — validates and creates a user."""

    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ['email', 'username', 'full_name', 'password', 'password_confirm']

    def validate(self, data):
        """Ensure both password fields match."""
        if data['password'] != data['password_confirm']:
            raise serializers.ValidationError({'password_confirm': 'Passwords do not match.'})
        return data

    def create(self, validated_data):
        """Remove confirm field before creating the user."""
        validated_data.pop('password_confirm')
        return User.objects.create_user(**validated_data)


class LoginSchema(serializers.Serializer):
    """Schema for login — validates credentials."""

    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data):
        """Authenticate the user and attach to validated data."""
        user = authenticate(username=data['email'], password=data['password'])
        if not user:
            raise serializers.ValidationError('Invalid email or password.')
        if not user.is_active:
            raise serializers.ValidationError('Account is disabled.')
        data['user'] = user
        return data


class UserSchema(serializers.ModelSerializer):
    """Read-only schema for returning user data in responses."""

    class Meta:
        model = User
        fields = ['id', 'email', 'username', 'full_name', 'avatar_url', 'created_at']
        read_only_fields = fields


class UserUpdateSchema(serializers.ModelSerializer):
    """Schema for updating profile fields."""

    class Meta:
        model = User
        fields = ['full_name', 'avatar_url', 'username']