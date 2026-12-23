from inertia import render

from accounts.models import Organization
from accounts.permissions import has_permission
from ledger.models import Account
from .models import BankAccount


def _org(request):
    oid = request.session.get("org_id")
    return Organization.objects.filter(pk=oid).first() if oid else None


def banking_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "banking.read"):
        return render(request, "Error", {"status": 403})
    accounts = list(BankAccount.objects.filter(organization=org).values("id", "name", "account_number", "bank_name", "currency", "opening_balance"))
    gl = list(Account.objects.filter(organization=org, is_active=True).values("id", "code", "name"))
    return render(request, "Banking", {"bank_accounts": accounts, "gl_accounts": gl})


def banking_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "banking.create"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        gl = Account.objects.filter(pk=data.get("gl_account_id"), organization=org).first()
        if gl:
            BankAccount.objects.create(organization=org, name=data.get("name", ""), account_number=data.get("account_number", ""), bank_name=data.get("bank_name", ""), currency=data.get("currency", "PKR"), gl_account=gl, opening_balance=data.get("opening_balance", 0))
    accounts = list(BankAccount.objects.filter(organization=org).values("id", "name", "account_number", "bank_name", "currency", "opening_balance"))
    gl = list(Account.objects.filter(organization=org, is_active=True).values("id", "code", "name"))
    return render(request, "Banking", {"bank_accounts": accounts, "gl_accounts": gl})