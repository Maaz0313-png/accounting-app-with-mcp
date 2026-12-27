from django.urls import path
from . import views

urlpatterns = [
    path('<int:invoice_id>/submit/', views.FbrSubmitAPI.as_view(), name='fbr-submit'),
    path('', views.FbrSubmissionListAPI.as_view(), name='fbr-list'),
    path('sandbox/', views.FbrSandboxToggleAPI.as_view(), name='fbr-sandbox'),
]