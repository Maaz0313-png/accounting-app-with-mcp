from django.urls import path
from . import views

urlpatterns = [
    path('trial-balance/', views.TrialBalanceAPI.as_view(), name='trial-balance'),
    path('profit-loss/', views.ProfitLossAPI.as_view(), name='profit-loss'),
    path('balance-sheet/', views.BalanceSheetAPI.as_view(), name='balance-sheet'),
]