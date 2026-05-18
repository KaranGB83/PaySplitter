"""Messenger URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    # Frontend page
    path('', views.messenger_page, name='messenger_page'),

    path('groups/<int:group_id>/messages/', views.messages_view, name='messages'),
]