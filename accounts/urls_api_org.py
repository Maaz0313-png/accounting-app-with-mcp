from django.urls import path
from . import views

urlpatterns = [
    path('', views.OrgAPI.as_view(), name='org-detail'),
]
