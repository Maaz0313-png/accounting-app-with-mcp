from django.urls import path
from . import views

urlpatterns = [
    path('employees/', views.EmployeeListAPI.as_view(), name='employee-list'),
    path('pay-runs/', views.PayRunListAPI.as_view(), name='payrun-list'),
    path('tax-slabs/', views.TaxSlabListAPI.as_view(), name='taxslab-list'),
]
