"""Messenger URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('groups/<int:group_id>/messages/', views.messages_view, name='messages'),
]