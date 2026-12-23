from django.urls import path
from .views import sales_create, sales_index

urlpatterns = [
    path("sales/", sales_index, name="sales"),
    path("sales/create/", sales_create, name="sales_create"),
]