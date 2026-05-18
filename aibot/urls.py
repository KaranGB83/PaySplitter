"""AI Bot URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    path('parse/natural/', views.parse_natural_view, name='parse-natural'),
    path('parse/bill/', views.parse_bill_view, name='parse-bill'),
]