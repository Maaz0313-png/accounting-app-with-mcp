from django.urls import path
from . import views

urlpatterns = [
    path('', views.BillListAPI.as_view(), name='bill-list'),
]
