from django.urls import path

from .views import (create_org, dashboard, login_view, logout_view, mfa_verify, org_settings,
                    signup, switch_org, PasswordResetView, PasswordResetDoneView,
                    PasswordResetConfirmView, PasswordResetCompleteView)

urlpatterns = [
    path("signup/", signup, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("mfa/", mfa_verify, name="mfa_verify"),
    path("orgs/create/", create_org, name="create_org"),
    path("orgs/<int:org_id>/switch/", switch_org, name="switch_org"),
    path("orgs/settings/", org_settings, name="org_settings"),
    path("password-reset/", PasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password-reset/confirm/<uidb64>/<token>/", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password-reset/complete/", PasswordResetCompleteView.as_view(), name="password_reset_complete"),
    path("", dashboard, name="dashboard"),
]