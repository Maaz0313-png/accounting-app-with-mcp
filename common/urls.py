from django.urls import path
from .views import approvals_index, auditlog_index

urlpatterns = [
    path("approvals/", approvals_index, name="approvals"),
    path("audit-log/", auditlog_index, name="audit_log"),
]