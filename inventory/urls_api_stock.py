from django.urls import path
from . import views

urlpatterns = [
    path('', views.StockMoveListAPI.as_view(), name='stock-list'),
]
