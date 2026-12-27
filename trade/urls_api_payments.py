from django.urls import path
from . import views

urlpatterns = [
    path('', views.PaymentListAPI.as_view(), name='payment-list'),
]
