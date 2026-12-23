from inertia import render

from accounts.permissions import has_permission
from .models import Account, AccountType, FiscalPeriod
from accounts.models import Organization


def _org(request):
    oid = request.session.get("org_id")
    return Organization.objects.filter(pk=oid).first() if oid else None


def accounts_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "account.read"):
        return render(request, "Error", {"status": 403})
    accounts = list(Account.objects.filter(organization=org).values("id", "code", "name", "type", "parent_id", "is_active"))
    return render(request, "Accounts", {"accounts": accounts, "types": [c[0] for c in AccountType.choices]})


def accounts_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "account.write"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        Account.objects.create(
            organization=org,
            code=data.get("code", ""),
            name=data.get("name", ""),
            type=data.get("type", "asset"),
            parent_id=data.get("parent_id") or None,
        )
    return render(request, "Accounts", {"accounts": list(Account.objects.filter(organization=org).values("id", "code", "name", "type", "parent_id", "is_active")),
                                       "types": [c[0] for c in AccountType.choices]})


from .models import JournalEntry, JournalLine, JournalStatus
from .reports import balance_sheet, profit_and_loss, trial_balance
from .services import post_journal


def journals_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "journal.read"):
        return render(request, "Error", {"status": 403})
    entries = list(JournalEntry.objects.filter(organization=org).values("id", "number", "date", "narration", "status"))
    return render(request, "Journals", {"entries": entries})


def journals_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "journal.create"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        period = FiscalPeriod.objects.filter(organization=org).first()
        JournalEntry.objects.create(organization=org, period=period, number=data.get("number", ""), date=data.get("date", "2026-01-01"), narration=data.get("narration", ""))
    entries = list(JournalEntry.objects.filter(organization=org).values("id", "number", "date", "narration", "status"))
    return render(request, "Journals", {"entries": entries})

def reports_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "report.read"):
        return render(request, "Error", {"status": 403})
    tb = trial_balance(org)
    pl = profit_and_loss(org, None, None)
    bs = balance_sheet(org)
    return render(request, "Reports", {
        "trial_balance": [{"code": r["account"].code, "name": r["account"].name, "debit": str(r["debit"]), "credit": str(r["credit"]), "balance": str(r["balance"])} for r in tb],
        "pl": {"income": str(pl["income"]), "expense": str(pl["expense"]), "net": str(pl["net"])},
        "bs": {"assets": str(bs["assets"]), "liabilities": str(bs["liabilities"]), "equity": str(bs["equity"])},
    })
