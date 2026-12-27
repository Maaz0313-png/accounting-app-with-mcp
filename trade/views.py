from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views import View
import json

from .models import Party, PartyType, Invoice, InvoiceStatus, InvoiceLine, Bill, BillStatus, BillLine, Payment, Allocation, TaxCode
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


class PartyListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        parties = Party.objects.filter(organization=org).values(
            "id", "type", "name", "email", "phone", "tax_number"
        )
        return JsonResponse({"parties": list(parties)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        party = Party.objects.create(
            organization=org,
            type=data["type"],
            name=data["name"],
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            tax_number=data.get("tax_number", ""),
        )
        return JsonResponse({"id": party.id, "name": party.name, "type": party.type})


class InvoiceListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        invoices = Invoice.objects.filter(organization=org).values(
            "id", "number", "date", "due_date", "status", "subtotal", "tax", "total", "party__name"
        ).order_by("-date")[:50]
        return JsonResponse({"invoices": list(invoices)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        invoice = Invoice.objects.create(
            organization=org,
            party_id=data["party_id"],
            number=data["number"],
            date=data["date"],
            due_date=data.get("due_date"),
            status=data.get("status", "draft"),
            subtotal=data.get("subtotal", 0),
            tax=data.get("tax", 0),
            total=data.get("total", 0),
        )
        for line in data.get("lines", []):
            InvoiceLine.objects.create(
                invoice=invoice,
                description=line["description"],
                quantity=line.get("quantity", 1),
                unit_price=line.get("unit_price", 0),
                tax_rate=line.get("tax_rate", 0),
                amount=line.get("amount", 0),
            )
        return JsonResponse({"id": invoice.id, "number": invoice.number, "status": invoice.status})


class BillListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        bills = Bill.objects.filter(organization=org).values(
            "id", "number", "vendor_number", "date", "due_date", "status", "subtotal", "tax", "total", "party__name"
        ).order_by("-date")[:50]
        return JsonResponse({"bills": list(bills)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        bill = Bill.objects.create(
            organization=org,
            party_id=data["party_id"],
            number=data["number"],
            vendor_number=data.get("vendor_number", ""),
            date=data["date"],
            due_date=data.get("due_date"),
            status=data.get("status", "draft"),
            subtotal=data.get("subtotal", 0),
            tax=data.get("tax", 0),
            total=data.get("total", 0),
        )
        return JsonResponse({"id": bill.id, "number": bill.number, "status": bill.status})


class PaymentListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        payments = Payment.objects.filter(organization=org).values(
            "id", "party__name", "date", "amount", "method", "reference"
        ).order_by("-date")[:50]
        return JsonResponse({"payments": list(payments)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        payment = Payment.objects.create(
            organization=org,
            party_id=data["party_id"],
            date=data["date"],
            amount=data["amount"],
            method=data.get("method", ""),
            reference=data.get("reference", ""),
        )
        for alloc in data.get("allocations", []):
            Allocation.objects.create(
                payment=payment,
                invoice_id=alloc["invoice_id"],
                amount=alloc["amount"],
            )
        return JsonResponse({"id": payment.id, "amount": str(payment.amount)})


class TaxCodeListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        codes = TaxCode.objects.filter(organization=org).values(
            "id", "code", "name", "rate", "inclusive", "withholding", "effective_from", "effective_to"
        )
        return JsonResponse({"tax_codes": list(codes)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        code = TaxCode.objects.create(
            organization=org,
            code=data["code"],
            name=data["name"],
            rate=data["rate"],
            inclusive=data.get("inclusive", False),
            withholding=data.get("withholding", False),
            effective_from=data["effective_from"],
            effective_to=data.get("effective_to"),
        )
        return JsonResponse({"id": code.id, "code": code.code})