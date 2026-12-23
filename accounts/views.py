import pyotp
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
from inertia import render as inertia_render
from django.utils import timezone
from django_ratelimit.decorators import ratelimit

from .models import User


def signup(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        username = email.split("@")[0]
        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return render(request, "accounts/signup.html")
        user = User.objects.create_user(username=username, email=email, password=password)
        login(request, user)
        return redirect("dashboard")
    return render(request, "accounts/signup.html")


@ratelimit(key="ip", rate="5/m", method="POST", block=True)
def login_view(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        user = User.objects.filter(email=email).first()
        if user and user.locked_until and user.locked_until > timezone.now():
            messages.error(request, "Account temporarily locked")
            return render(request, "accounts/login.html")
        authed = authenticate(request, username=email, password=password)
        if authed is None:
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:
                    user.locked_until = timezone.now() + timezone.timedelta(minutes=15)
                user.save(update_fields=["failed_login_attempts", "locked_until"])
            messages.error(request, "Invalid credentials")
            return render(request, "accounts/login.html")
        if user and user.mfa_enabled:
            request.session["mfa_user_id"] = user.id
            return redirect("mfa_verify")
        if user:
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
        login(request, authed)
        return redirect("dashboard")
    return render(request, "accounts/login.html")


def mfa_verify(request):
    uid = request.session.get("mfa_user_id")
    if not uid:
        return redirect("login")
    user = User.objects.get(pk=uid)
    if request.method == "POST":
        code = request.POST.get("code", "")
        totp = pyotp.TOTP(user.mfa_secret)
        if totp.verify(code, valid_window=1):
            del request.session["mfa_user_id"]
            user.failed_login_attempts = 0
            user.locked_until = None
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            login(request, user)
            return redirect("dashboard")
        messages.error(request, "Invalid MFA code")
    return render(request, "accounts/mfa_verify.html")


def logout_view(request):
    logout(request)
    return redirect("login")


from django.shortcuts import get_object_or_404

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


def create_org(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        slug = request.POST.get("slug", "").strip().lower()
        org = Organization.objects.create(name=name, slug=slug)
        Membership.objects.create(user=request.user, organization=org, role_name="owner")
        request.session["org_id"] = org.id
        AuditLog.objects.create(user=request.user, organization=org, action="org.create",
                                target_model="Organization", target_id=str(org.id), source="web")
        return redirect("dashboard")
    return render(request, "accounts/create_org.html")


def switch_org(request, org_id):
    if not request.user.is_authenticated:
        return redirect("login")
    org = get_object_or_404(Organization, pk=org_id, memberships__user=request.user)
    request.session["org_id"] = org.id
    return redirect("dashboard")


def org_settings(request):
    if not request.user.is_authenticated:
        return redirect("login")
    org = _current_org(request)
    if org is None:
        return redirect("create_org")
    if request.method == "POST":
        org.name = request.POST.get("name", org.name)
        org.base_currency = request.POST.get("base_currency", org.base_currency)
        org.timezone = request.POST.get("timezone", org.timezone)
        org.tax_number = request.POST.get("tax_number", org.tax_number)
        org.save()
        AuditLog.objects.create(user=request.user, organization=org, action="org.update",
                                target_model="Organization", target_id=str(org.id), source="web")
        return redirect("org_settings")
    return inertia_render(request, "Settings", {"org": {"id": org.id, "name": org.name, "base_currency": org.base_currency, "timezone": org.timezone, "tax_number": org.tax_number}})


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("login")
    org = _current_org(request)
    return render(request, "accounts/dashboard.html", {"org": org})