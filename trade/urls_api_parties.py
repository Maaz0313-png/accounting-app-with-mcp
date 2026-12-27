from django.urls import path
from . import views

urlpatterns = [
    path('', views.PartyListAPI.as_view(), name='party-list'),
]