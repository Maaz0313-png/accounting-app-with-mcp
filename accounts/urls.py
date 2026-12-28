from django.urls import path

from .views import (
    accounts_page, audit_log_page, banking_page, connected_agents_page,
    create_org, dashboard, inventory_page, journals_page, login_view, approval_decision,
    logout_view, mfa_verify, org_settings, approvals_page, reports_page,
    sales_page, settings_page, signup,
    PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView,
    PasswordResetCompleteView, purchases_page,
)

urlpatterns = [
    path("signup/", signup, name="signup"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("mfa/", mfa_verify, name="mfa_verify"),
    path("orgs/create/", create_org, name="create_org"),
    path("orgs/settings/", org_settings, name="org_settings"),
    path("", dashboard, name="dashboard"),
    path("accounts/", accounts_page, name="accounts"),
    path("journals/", journals_page, name="journals"),
    path("sales/", sales_page, name="sales"),
    path("purchases/", purchases_page, name="purchases"),
    path("banking/", banking_page, name="banking"),
    path("inventory/", inventory_page, name="inventory"),
    path("reports/", reports_page, name="reports"),
    path("settings/", settings_page, name="settings_page"),
    path("approvals/", approvals_page, name="approvals"),
    path("approvals/<int:approval_id>/<str:decision>/", approval_decision, name="approval_decision"),
    path("connected-agents/", connected_agents_page, name="connected_agents"),
    path("audit-log/", audit_log_page, name="audit_log"),
    path("password-reset/", PasswordResetView.as_view(), name="password_reset"),
    path("password-reset/done/", PasswordResetDoneView.as_view(), name="password_reset_done"),
    path("password-reset/confirm/<uidb64>/<token>/", PasswordResetConfirmView.as_view(), name="password_reset_confirm"),
    path("password-reset/complete/", PasswordResetCompleteView.as_view(), name="password_reset_complete"),
]
