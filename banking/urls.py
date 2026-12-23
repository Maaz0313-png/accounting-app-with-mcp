from django.urls import path
from .views import banking_create, banking_index

urlpatterns = [
    path("banking/", banking_index, name="banking"),
    path("banking/create/", banking_create, name="banking_create"),
]