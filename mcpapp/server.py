"""MCP server tool implementations backed by the shared service layer."""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
import json

from accounts.models import Membership, Organization, Permission
from ledger.models import Account, JournalEntry, JournalLine
from ledger.services import post_journal
from ledger.reports import trial_balance as _tb
from trade.models import Party, Invoice, Bill, Payment
from banking.models import BankAccount, StatementLine


User = get_user_model()


# ── helpers ──────────────────────────────────────────────────────────────────

def _org_from_request(request):
    """Return the Organization bound to the current OAuth token/session."""
    # OAuth token → org is stored on the AccessToken via a custom field or
    # derived from the grant. For now fall back to session org.
    org_id = request.session.get("org_id")
    if org_id:
        return Organization.objects.filter(pk=org_id).first()
    return None


def _check_permission(user, org, code):
    if not user or not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    m = Membership.objects.filter(user=user, organization=org).select_related("role").first()
    if not m:
        return False
    if m.role_name in ("owner", "admin"):
        return True
    if m.role and m.role.permissions.filter(code=code).exists():
        return True
    return False


def _error(code, message, http_status=400):
    return JsonResponse({"error": code, "message": message}, status=http_status)


# ── MCP tools ────────────────────────────────────────────────────────────────

@csrf_exempt
@require_http_methods(["GET"])
def whoami(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    return JsonResponse({
        "user": user.email if user else None,
        "organization": org.name if org else None,
        "org_id": org.id if org else None,
    })


@csrf_exempt
@require_http_methods(["GET"])
def list_permissions(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not user or not org:
        return _error("not_authenticated", "User or organization not found", 401)
    perms = set()
    m = Membership.objects.filter(user=user, organization=org).select_related("role").first()
    if m:
        if m.role_name in ("owner", "admin"):
            perms = set(Permission.objects.values_list("code", flat=True))
        elif m.role:
            perms = set(m.role.permissions.values_list("code", flat=True))
    return JsonResponse({"permissions": sorted(perms)})


@csrf_exempt
@require_http_methods(["GET"])
def get_trial_balance(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "report.read"):
        return _error("insufficient_scope", "report.read required", 403)
    to_date = request.GET.get("to_date")
    data = _tb(org, to_date=to_date)
    lines = [
        {
            "account": r["account"].name,
            "code": r["account"].code,
            "type": r["account"].type,
            "debit": str(r["debit"]),
            "credit": str(r["credit"]),
            "balance": str(r["balance"]),
        }
        for r in data
    ]
    return JsonResponse({"lines": lines})


@csrf_exempt
@require_http_methods(["POST"])
def create_journal_draft(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "journal.create"):
        return _error("insufficient_scope", "journal.create required", 403)
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return _error("invalid_json", "Request body must be JSON", 400)
    period_id = body.get("period_id")
    number = body.get("number")
    date = body.get("date")
    narration = body.get("narration", "")
    lines = body.get("lines", [])
    if not all([period_id, number, date]):
        return _error("missing_fields", "period_id, number, date required", 400)
    entry = JournalEntry.objects.create(
        organization=org,
        period_id=period_id,
        number=number,
        date=date,
        narration=narration,
        created_by=user,
    )
    for line in lines:
        JournalLine.objects.create(
            entry=entry,
            account_id=line["account_id"],
            debit=line.get("debit", 0),
            credit=line.get("credit", 0),
            description=line.get("description", ""),
        )
    return JsonResponse({"id": entry.id, "number": entry.number, "status": entry.status}, status=201)


@csrf_exempt
@require_http_methods(["POST"])
def post_document(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "journal.post"):
        return _error("insufficient_scope", "journal.post required", 403)
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return _error("invalid_json", "Request body must be JSON", 400)
    pk = body.get("id")
    try:
        entry = JournalEntry.objects.get(pk=pk, organization=org)
    except JournalEntry.DoesNotExist:
        return _error("not_found", "Journal entry not found", 404)
    try:
        posted = post_journal(entry, user, source="mcp", org=org)
    except ValueError as e:
        return _error("validation_error", str(e), 400)
    return JsonResponse({"id": posted.id, "status": posted.status})


@csrf_exempt
@require_http_methods(["GET"])
def search_accounts(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "account.read"):
        return _error("insufficient_scope", "account.read required", 403)
    q = request.GET.get("q", "")
    accounts = Account.objects.filter(organization=org, is_active=True)
    if q:
        accounts = accounts.filter(name__icontains=q) | accounts.filter(code__icontains=q)
    data = [{"id": a.id, "code": a.code, "name": a.name, "type": a.type} for a in accounts[:20]]
    return JsonResponse({"accounts": data})