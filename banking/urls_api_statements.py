from django.urls import path
from . import views

urlpatterns = [
    path('', views.StatementLineListAPI.as_view(), name='statement-list'),
]
