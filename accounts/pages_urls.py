"""Accounts frontend page URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('', views.accounts_page, name='accounts_page'),
    path('login/', views.accounts_page, name='login_page'),
    path('register/', views.accounts_page, name='register_page'),
]
