from django.urls import path

from .views import accounts_create, accounts_index, journals_create, journals_index, reports_index

urlpatterns = [
    path("accounts/", accounts_index, name="accounts"),
    path("accounts/create/", accounts_create, name="accounts_create"),
    path("journals/", journals_index, name="journals"),
    path("journals/create/", journals_create, name="journals_create"),
    path("reports/", reports_index, name="reports"),
]