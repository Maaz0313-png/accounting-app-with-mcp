from functools import wraps

from django.core.exceptions import PermissionDenied

from .models import Membership, Permission, Role


SYSTEM_PERMISSIONS = [
    "company.settings.read", "company.settings.write",
    "users.manage", "roles.manage",
    "account.read", "account.write",
    "journal.read", "journal.create", "journal.post", "journal.reverse",
    "sales.read", "sales.create", "sales.post",
    "purchase.read", "purchase.create", "purchase.post",
    "banking.read", "banking.create", "banking.reconcile",
    "inventory.read", "inventory.create",
    "payroll.read", "payroll.run",
    "report.read",
    "period.close",
    "audit.read",
    "approval.read", "approval.approve", "approval.reject",
    "sales.update", "sales.send", "purchase.update", "purchase.pay",
    "journal.approve", "inventory.update", "inventory.adjust",
    "banking.write", "payroll.write", "payroll.post", "fbr.read", "fbr.submit",
]


def seed_permissions():
    for code in SYSTEM_PERMISSIONS:
        Permission.objects.get_or_create(code=code)


def user_permissions(user, org):
    if org is None:
        return set()
    m = Membership.objects.filter(user=user, organization=org).select_related("role").first()
    if m is None:
        return set()
    if m.role_name in ("owner", "admin"):
        return set(SYSTEM_PERMISSIONS)
    if m.role and m.role.permissions.exists():
        return set(m.role.permissions.values_list("code", flat=True))
    return set()


def has_permission(user, org, code):
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    return code in user_permissions(user, org)


def require_permission(code):
    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            org = request.session.get("org_id")
            from .models import Organization
            org_obj = Organization.objects.filter(pk=org).first() if org else None
            if not has_permission(request.user, org_obj, code):
                raise PermissionDenied
            return view(request, *args, **kwargs)
        return wrapper
    return decorator
