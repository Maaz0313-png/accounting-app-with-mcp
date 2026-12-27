from django.urls import path
from . import views

urlpatterns = [
    path('', views.AccountListAPI.as_view(), name='account-list'),
    path('create/', views.AccountCreateAPI.as_view(), name='account-create'),
    path('opening-balances/', views.OpeningBalancesImportAPI.as_view(), name='opening-balances'),
]