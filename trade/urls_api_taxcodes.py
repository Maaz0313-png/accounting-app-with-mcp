from django.urls import path
from . import views

urlpatterns = [
    path('', views.TaxCodeListAPI.as_view(), name='taxcode-list'),
]
