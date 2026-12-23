from django.urls import path
from .views import purchases_create, purchases_index, sales_create, sales_index

urlpatterns = [
    path("sales/", sales_index, name="sales"),
    path("sales/create/", sales_create, name="sales_create"),
    path("purchases/", purchases_index, name="purchases"),
    path("purchases/create/", purchases_create, name="purchases_create"),
]