from django.urls import path
from .views import approvals_index, auditlog_index, connected_agents_index

urlpatterns = [
    path("approvals/", approvals_index, name="approvals"),
    path("audit-log/", auditlog_index, name="audit_log"),
    path("connected-agents/", connected_agents_index, name="connected_agents"),
]
