"""Messenger Schemas."""
from rest_framework import serializers
from .models import Message
from accounts.schema import UserSchema


class MessageSchema(serializers.ModelSerializer):
    """Output serializer for a chat message."""
    sender = UserSchema(read_only=True)

    class Meta:
        model = Message
        fields = ['id', 'group', 'sender', 'text', 'linked_expense', 'created_at']
        read_only_fields = ['id', 'group', 'sender', 'created_at']


class MessageCreateSchema(serializers.ModelSerializer):
    """Input schema for sending a message."""
    class Meta:
        model = Message
        fields = ['text', 'linked_expense']