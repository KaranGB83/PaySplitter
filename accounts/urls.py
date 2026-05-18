from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),   # ← add this (GET → HTML)
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),
    path('search/', views.search_users_view, name='search-users'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
]