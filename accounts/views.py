import pyotp
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.views import PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.http import HttpResponseForbidden
from django.shortcuts import redirect, render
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


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("login")
    return render(request, "accounts/dashboard.html")