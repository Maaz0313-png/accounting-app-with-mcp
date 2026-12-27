from django.http import JsonResponse
from django.views import View
import json, csv, io
from django.core.files.base import ContentFile

from .models import BankAccount, StatementLine, Cheque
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


class BankAccountListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        accounts = BankAccount.objects.filter(organization=org, is_active=True).values(
            "id", "name", "account_number", "bank_name", "currency", "opening_balance"
        )
        return JsonResponse({"bank_accounts": list(accounts)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        account = BankAccount.objects.create(
            organization=org,
            name=data["name"],
            account_number=data.get("account_number", ""),
            bank_name=data.get("bank_name", ""),
            currency=data.get("currency", "PKR"),
            opening_balance=data.get("opening_balance", 0),
        )
        return JsonResponse({"id": account.id, "name": account.name})


class StatementImportAPI(View):
    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        bank_account_id = request.POST.get("bank_account_id")
        file_obj = request.FILES.get("file")
        if not bank_account_id or not file_obj:
            return JsonResponse({"error": "bank_account_id and file required"}, status=400)
        try:
            bank_account = BankAccount.objects.get(pk=bank_account_id, organization=org)
        except BankAccount.DoesNotExist:
            return JsonResponse({"error": "Bank account not found"}, status=404)
        content = file_obj.read().decode("utf-8")
        reader = csv.DictReader(io.StringIO(content))
        created = 0
        for row in reader:
            StatementLine.objects.create(
                bank_account=bank_account,
                date=row.get("date", ""),
                description=row.get("description", ""),
                amount=row.get("amount", 0),
                reference=row.get("reference", ""),
            )
            created += 1
        return JsonResponse({"imported": created})


class StatementLineListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        bank_account_id = request.GET.get("bank_account_id")
        qs = StatementLine.objects.filter(bank_account__organization=org)
        if bank_account_id:
            qs = qs.filter(bank_account_id=bank_account_id)
        lines = qs.values("id", "date", "description", "amount", "reference", "matched").order_by("-date")[:100]
        return JsonResponse({"statement_lines": list(lines)})


class ChequeListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        cheques = Cheque.objects.filter(bank_account__organization=org).values(
            "id", "number", "payee", "amount", "date", "status"
        ).order_by("-date")[:50]
        return JsonResponse({"cheques": list(cheques)})