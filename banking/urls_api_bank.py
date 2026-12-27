from django.urls import path
from . import views

urlpatterns = [
    path('', views.BankAccountListAPI.as_view(), name='bank-list'),
    path('import/', views.StatementImportAPI.as_view(), name='statement-import'),
]
