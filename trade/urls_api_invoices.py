from django.urls import path
from . import views

urlpatterns = [
    path('', views.InvoiceListAPI.as_view(), name='invoice-list'),
]