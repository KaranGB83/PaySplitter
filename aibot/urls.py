"""AI Bot URL patterns."""
from django.urls import path
from . import views

urlpatterns = [
    # Frontend page
    path('', views.aibot_page, name='aibot_page'),

    path('parse/natural/', views.parse_natural_view, name='parse-natural'),
    path('parse/bill/', views.parse_bill_view, name='parse-bill'),
]