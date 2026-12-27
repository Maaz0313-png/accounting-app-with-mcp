from django.urls import path
from . import views

urlpatterns = [
    path('', views.ChequeListAPI.as_view(), name='cheque-list'),
]
