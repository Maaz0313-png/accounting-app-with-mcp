from django.urls import path
from . import views

urlpatterns = [
    path('', views.WarehouseListAPI.as_view(), name='warehouse-list'),
]
