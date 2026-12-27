"""MCP server tool implementations backed by the shared service layer."""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
import json

from accounts.models import AuditLog, Membership, Organization, Permission
from ledger.models import Account, JournalEntry, JournalLine
from ledger.services import post_journal
from ledger.reports import trial_balance as _tb, profit_and_loss as _pnl, balance_sheet as _bs
from trade.models import Party, Invoice, Bill, Payment
from banking.models import BankAccount, StatementLine
from trade.models import Invoice, Bill
from inventory.models import Product, StockMove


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
def list_invoices(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "sales.read"):
        return _error("insufficient_scope", "sales.read required", 403)
    status = request.GET.get("status")
    invoices = Invoice.objects.filter(organization=org).select_related("party").order_by("-date")
    if status:
        invoices = invoices.filter(status=status)
    data = [{
        "id": invoice.id,
        "number": invoice.number,
        "party": invoice.party.name,
        "date": str(invoice.date),
        "due_date": str(invoice.due_date) if invoice.due_date else None,
        "status": invoice.status,
        "subtotal": str(invoice.subtotal),
        "tax": str(invoice.tax),
        "total": str(invoice.total),
    } for invoice in invoices[:50]]
    return JsonResponse({"invoices": data})


@csrf_exempt
@require_http_methods(["GET"])
def list_bills(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "purchase.read"):
        return _error("insufficient_scope", "purchase.read required", 403)
    status = request.GET.get("status")
    bills = Bill.objects.filter(organization=org).select_related("party").order_by("-date")
    if status:
        bills = bills.filter(status=status)
    data = [{
        "id": bill.id,
        "number": bill.number,
        "vendor": bill.party.name,
        "vendor_number": bill.vendor_number,
        "date": str(bill.date),
        "due_date": str(bill.due_date) if bill.due_date else None,
        "status": bill.status,
        "subtotal": str(bill.subtotal),
        "tax": str(bill.tax),
        "total": str(bill.total),
    } for bill in bills[:50]]
    return JsonResponse({"bills": data})


@csrf_exempt
@require_http_methods(["GET"])
def list_journals(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "journal.read"):
        return _error("insufficient_scope", "journal.read required", 403)
    journals = JournalEntry.objects.filter(organization=org).order_by("-date")[:50]
    data = [{"id": entry.id, "number": entry.number, "date": str(entry.date), "narration": entry.narration, "status": entry.status} for entry in journals]
    return JsonResponse({"journals": data})


@csrf_exempt
@require_http_methods(["GET"])
def list_inventory(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "inventory.read"):
        return _error("insufficient_scope", "inventory.read required", 403)
    products = Product.objects.filter(organization=org).order_by("sku")[:100]
    moves = StockMove.objects.filter(organization=org).select_related("product", "warehouse").order_by("-date")[:50]
    return JsonResponse({
        "products": [{"id": product.id, "sku": product.sku, "name": product.name, "unit": product.unit, "reorder_point": str(product.reorder_point)} for product in products],
        "stock_moves": [{"id": move.id, "product": move.product.name, "warehouse": move.warehouse.name, "type": move.type, "quantity": str(move.quantity), "date": str(move.date)} for move in moves],
    })


@csrf_exempt
@require_http_methods(["GET"])
def get_profit_loss(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "report.read"):
        return _error("insufficient_scope", "report.read required", 403)
    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    if not from_date or not to_date:
        return _error("missing_fields", "from_date and to_date required", 400)
    data = _pnl(org, from_date, to_date)
    return JsonResponse({"income": str(data["income"]), "expense": str(data["expense"]), "net": str(data["net"])})


@csrf_exempt
@require_http_methods(["GET"])
def get_balance_sheet(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "report.read"):
        return _error("insufficient_scope", "report.read required", 403)
    data = _bs(org, request.GET.get("to_date") or None)
    return JsonResponse({"assets": str(data["assets"]), "liabilities": str(data["liabilities"]), "equity": str(data["equity"]), "check": data["check"]})


@csrf_exempt
@require_http_methods(["GET"])
def list_audit_logs(request):
    org = _org_from_request(request)
    user = request.user if request.user.is_authenticated else None
    if not _check_permission(user, org, "audit.read"):
        return _error("insufficient_scope", "audit.read required", 403)
    logs = AuditLog.objects.filter(organization=org).select_related("user").order_by("-created_at")[:100]
    data = [{"id": log.id, "action": log.action, "target_model": log.target_model, "target_id": log.target_id, "source": log.source, "user": log.user.email if log.user else None, "created_at": log.created_at.isoformat()} for log in logs]
    return JsonResponse({"audit_logs": data})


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