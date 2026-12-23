from inertia import render

from accounts.models import Organization
from accounts.permissions import has_permission
from accounts.models import AuditLog
from .models import ApprovalRequest


def _org(request):
    oid = request.session.get("org_id")
    return Organization.objects.filter(pk=oid).first() if oid else None


def approvals_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "journal.read"):
        return render(request, "Error", {"status": 403})
    items = list(ApprovalRequest.objects.filter(organization=org).values("id", "action", "status", "created_at"))
    return render(request, "Approvals", {"items": items})


def auditlog_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "audit.read"):
        return render(request, "Error", {"status": 403})
    logs = list(AuditLog.objects.filter(organization=org).values("id", "action", "source", "created_at")[:100])
    return render(request, "AuditLog", {"logs": logs})