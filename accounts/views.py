import pyotp
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import (
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django_ratelimit.decorators import ratelimit
from inertia import inertia, render_inertia

from .models import AuditLog, Membership, Organization


def _current_org(request):
    org_id = request.session.get("org_id")
    if org_id:
        return Organization.objects.filter(pk=org_id, memberships__user=request.user).first()
    m = Membership.objects.filter(user=request.user).select_related("organization").first()
    if m:
        request.session["org_id"] = m.organization_id
        return m.organization
    return None


@inertia()
def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("login")
    org = _current_org(request)
    return {"org": org.name if org else None, "user": request.user.email}


@inertia()
def create_org(request):
    return {}


@inertia()
def org_settings(request):
    org = _current_org(request)
    if org is None:
        return redirect("create_org")
    return {"org": {"id": org.id, "name": org.name, "base_currency": org.base_currency,
                    "timezone": org.timezone, "tax_number": org.tax_number}}


@inertia()
def accounts_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def journals_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def sales_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def purchases_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def banking_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def inventory_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def reports_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def settings_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def approvals_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def connected_agents_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def audit_log_page(request):
    org = _current_org(request)
    return {"org": org.name if org else None}


@inertia()
def signup(request):
    return {}


@inertia()
def login_view(request):
    return {}


@inertia()
def mfa_verify(request):
    return {}


def logout_view(request):
    logout(request)
    return redirect("login")


@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def login_post(request):
    if request.method != "POST":
        return redirect("login")
    email = request.POST.get("email", "").strip().lower()
    password = request.POST.get("password", "")
    from django.contrib.auth import authenticate as _authenticate
    user = _authenticate(request, username=email, password=password)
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