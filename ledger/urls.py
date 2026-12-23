from django.urls import path

from .views import accounts_create, accounts_index

urlpatterns = [
    path("accounts/", accounts_index, name="accounts"),
    path("accounts/create/", accounts_create, name="accounts_create"),
]