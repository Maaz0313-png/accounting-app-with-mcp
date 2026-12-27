from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.db.models import Sum
from django.utils.decorators import method_decorator
from django.views import View
from decimal import Decimal

from .models import Account, AccountType, FiscalPeriod, JournalEntry, JournalLine, JournalStatus
from .reports import trial_balance, profit_and_loss, balance_sheet
from accounts.models import Membership


def _org(request):
    org_id = request.session.get("org_id")
    if not org_id:
        return None
    from accounts.models import Organization
    return Organization.objects.filter(pk=org_id, memberships__user=request.user).first()


def _require_org(request):
    org = _org(request)
    if not org:
        return JsonResponse({"error": "No organization selected"}, status=400)
    return org


class AccountListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        accounts = Account.objects.filter(organization=org, is_active=True).values(
            "id", "code", "name", "type", "parent_id"
        )
        return JsonResponse({"accounts": list(accounts)})


class AccountCreateAPI(View):
    def post(self, request):
        import json
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        account = Account.objects.create(
            organization=org,
            code=data["code"],
            name=data["name"],
            type=data["type"],
            parent_id=data.get("parent_id"),
        )
        return JsonResponse({"id": account.id, "code": account.code, "name": account.name})


class JournalListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        journals = JournalEntry.objects.filter(organization=org).values(
            "id", "number", "date", "narration", "status", "created_at"
        ).order_by("-date")[:50]
        return JsonResponse({"journals": list(journals)})


class JournalCreateAPI(View):
    def post(self, request):
        import json
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        from accounts.models import User
        entry = JournalEntry.objects.create(
            organization=org,
            period_id=data["period_id"],
            number=data["number"],
            date=data["date"],
            narration=data.get("narration", ""),
            created_by=request.user,
        )
        for line in data.get("lines", []):
            JournalLine.objects.create(
                entry=entry,
                account_id=line["account_id"],
                debit=line.get("debit", 0),
                credit=line.get("credit", 0),
                description=line.get("description", ""),
            )
        return JsonResponse({"id": entry.id, "number": entry.number, "status": entry.status})


class JournalPostAPI(View):
    def post(self, request, pk):
        import json
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        try:
            entry = JournalEntry.objects.get(pk=pk, organization=org)
        except JournalEntry.DoesNotExist:
            return JsonResponse({"error": "Journal not found"}, status=404)
        from .services import post_journal
        try:
            posted = post_journal(entry, request.user, org=org)
        except ValueError as e:
            return JsonResponse({"error": str(e)}, status=400)
        return JsonResponse({"id": posted.id, "status": posted.status})


class TrialBalanceAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        to_date = request.GET.get("to_date")
        tb = trial_balance(org, to_date=to_date)
        data = [
            {
                "account": r["account"].name,
                "code": r["account"].code,
                "type": r["account"].type,
                "debit": str(r["debit"]),
                "credit": str(r["credit"]),
                "balance": str(r["balance"]),
            }
            for r in tb
        ]
        total_d = sum((r["debit"] for r in tb), 0)
        total_c = sum((r["credit"] for r in tb), 0)
        return JsonResponse({"lines": data, "total_debit": str(total_d), "total_credit": str(total_c)})


class ProfitLossAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        from_date = request.GET.get("from_date")
        to_date = request.GET.get("to_date")
        if not from_date or not to_date:
            return JsonResponse({"error": "from_date and to_date required"}, status=400)
        pl = profit_and_loss(org, from_date=from_date, to_date=to_date)
        return JsonResponse(pl)


class BalanceSheetAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        to_date = request.GET.get("to_date")
        bs = balance_sheet(org, to_date=to_date)
        return JsonResponse(bs)


class OpeningBalancesImportAPI(View):
    """GL-5: Opening balances with guided import."""
    def post(self, request):
        import json, csv, io
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        period_id = data.get("period_id")
        date = data.get("date")
        balances = data.get("balances", [])  # [{account_id, debit, credit}]
        if not all([period_id, date]):
            return _error_response("missing_fields", "period_id and date required", 400)
        try:
            period = FiscalPeriod.objects.get(pk=period_id, organization=org)
        except FiscalPeriod.DoesNotExist:
            return _error_response("not_found", "Period not found", 404)
        # Validate that every debit has a matching credit
        total_debit = sum((Decimal(str(b.get("debit", 0))) for b in balances), Decimal("0"))
        total_credit = sum((Decimal(str(b.get("credit", 0))) for b in balances), Decimal("0"))
        if total_debit != total_credit:
            return _error_response("unbalanced", "Total debit must equal total credit", 400)
        from accounts.models import User
        entry = JournalEntry.objects.create(
            organization=org,
            period=period,
            number=f"OPEN-{date}",
            date=date,
            narration="Opening balances import",
            created_by=request.user,
            status="draft",
        )
        for b in balances:
            JournalLine.objects.create(
                entry=entry,
                account_id=b["account_id"],
                debit=b.get("debit", 0),
                credit=b.get("credit", 0),
                description="Opening balance",
            )
        return JsonResponse({"id": entry.id, "number": entry.number, "status": entry.status}, status=201)

    def _error_response(self, code, message, status):
        return JsonResponse({"error": code, "message": message}, status=status)