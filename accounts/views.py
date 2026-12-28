import pyotp
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from django.http import HttpResponse, HttpResponseForbidden, HttpResponseNotAllowed, JsonResponse
from django.views import View
from django_ratelimit.decorators import ratelimit
from inertia import render

from .models import AuditLog, Membership, Organization
from common.models import ApprovalRequest
from oauth2_provider.models import AccessToken


def _require_auth(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return None


def _current_org(request):
    if not request.user.is_authenticated:
        return None
    org_id = request.session.get("org_id")
    if org_id:
        return Organization.objects.filter(pk=org_id, memberships__user=request.user).first()
    m = Membership.objects.filter(user=request.user).select_related("organization").first()
    if m:
        request.session["org_id"] = m.organization_id
        return m.organization
    return None


def dashboard(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Dashboard", {"org": org.name if org else None, "user": request.user.email})


def create_org(request):
    redir = _require_auth(request)
    if redir:
        return redir
    return render(request, "CreateOrg", {})


def org_settings(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    if org is None:
        return redirect("create_org")
    return render(request, "OrgSettings", {"org": {"id": org.id, "name": org.name,
                    "base_currency": org.base_currency, "timezone": org.timezone, "tax_number": org.tax_number}})


def accounts_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Accounts", {"org": org.name if org else None})


def journals_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Journals", {"org": org.name if org else None})


def sales_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Sales", {"org": org.name if org else None})


def purchases_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Purchases", {"org": org.name if org else None})


def banking_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Banking", {"org": org.name if org else None})


def inventory_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Inventory", {"org": org.name if org else None})


def reports_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Reports", {"org": org.name if org else None})


def settings_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    return render(request, "Settings", {"org": org.name if org else None})


def approvals_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    items = list(ApprovalRequest.objects.filter(organization=org).select_related("requested_by", "reviewed_by").values(
        "id", "action", "status", "payload", "result", "idempotency_key", "mcp_client", "created_at",
        "requested_by__email", "reviewed_by__email", "reviewed_at",
    )) if org else []
    return render(request, "Approvals", {"org": org.name if org else None, "items": items})


def approval_decision(request, approval_id, decision):
    from django.shortcuts import redirect
    from common.approval_service import decide_approval
    from accounts.permissions import has_permission
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    permission = "approval.approve" if decision == "approved" else "approval.reject"
    if not org or not has_permission(request.user, org, permission):
        return HttpResponseForbidden()
    try:
        decide_approval(approval_id=approval_id, organization=org, reviewer=request.user, decision=decision)
    except (ApprovalRequest.DoesNotExist, ValueError):
        return HttpResponse("Approval is no longer pending or was not found.", status=409)
    return redirect("approvals")


def connected_agents_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    grants = list(AccessToken.objects.filter(user=request.user).values("id", "scope", "expires"))
    return render(request, "ConnectedAgents", {"org": org.name if org else None, "grants": grants})


def audit_log_page(request):
    redir = _require_auth(request)
    if redir:
        return redir
    org = _current_org(request)
    logs = list(AuditLog.objects.filter(organization=org).values("id", "action", "source", "created_at").order_by("-created_at")[:100]) if org else []
    return render(request, "AuditLog", {"org": org.name if org else None, "logs": logs})


def signup(request):
    return render(request, "Signup", {})


def login_view(request):
    if request.method == "POST":
        return login_post(request)
    return render(request, "Login", {"csrfToken": get_token(request)})


def mfa_verify(request):
    if request.method == "POST":
        return mfa_post(request)
    return render(request, "MfaVerify", {"csrfToken": get_token(request)})


def logout_view(request):
    logout(request)
    return redirect("login")


@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def login_post(request):
    if request.method != "POST":
        return redirect("login")
    email = request.POST.get("email", "").strip().lower()
    password = request.POST.get("password", "")
    user = authenticate(request, username=email, password=password)
    if user is None:
        messages.error(request, "Invalid credentials")
        return redirect("login")
    if user.mfa_enabled:
        request.session["mfa_user_id"] = user.id
        return redirect("mfa_verify")
    login(request, user)
    return redirect("dashboard")


def mfa_post(request):
    uid = request.session.get("mfa_user_id")
    if not uid:
        return redirect("login")
    from accounts.models import User
    user = User.objects.get(pk=uid)
    if request.method == "POST":
        code = request.POST.get("code", "")
        totp = pyotp.TOTP(user.mfa_secret)
        if totp.verify(code, valid_window=1):
            del request.session["mfa_user_id"]
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid MFA code")
    return redirect("mfa_verify")


class OrgAPI(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return JsonResponse({"error": "Not authenticated"}, status=401)
        org = _current_org(request)
        if not org:
            return JsonResponse({"error": "No organization selected"}, status=400)
        memberships = Membership.objects.filter(organization=org).select_related("user", "role").values(
            "id", "user__email", "role_name"
        )
        return JsonResponse({
            "id": org.id,
            "name": org.name,
            "base_currency": org.base_currency,
            "timezone": org.timezone,
            "tax_number": org.tax_number,
            "members": list(memberships),
        })
