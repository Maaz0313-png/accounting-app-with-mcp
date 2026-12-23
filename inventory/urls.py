from django.urls import path
from .views import inventory_create, inventory_index

urlpatterns = [
    path("inventory/", inventory_index, name="inventory"),
    path("inventory/create/", inventory_create, name="inventory_create"),
]