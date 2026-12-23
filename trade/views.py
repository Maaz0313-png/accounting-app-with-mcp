from inertia import render

from accounts.models import Organization
from accounts.permissions import has_permission
from .models import Invoice, Party, PartyType


def _org(request):
    oid = request.session.get("org_id")
    return Organization.objects.filter(pk=oid).first() if oid else None


def sales_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "sales.read"):
        return render(request, "Error", {"status": 403})
    invoices = list(Invoice.objects.filter(organization=org).values("id", "number", "date", "status", "total"))
    parties = list(Party.objects.filter(organization=org, type=PartyType.CUSTOMER).values("id", "name"))
    return render(request, "Sales", {"invoices": invoices, "parties": parties})


def sales_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "sales.create"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        party = Party.objects.filter(pk=data.get("party_id"), organization=org).first()
        if party:
            Invoice.objects.create(organization=org, party=party, number=data.get("number", ""), date=data.get("date", "2026-01-01"), total=data.get("total", 0))
    invoices = list(Invoice.objects.filter(organization=org).values("id", "number", "date", "status", "total"))
    parties = list(Party.objects.filter(organization=org, type=PartyType.CUSTOMER).values("id", "name"))
    return render(request, "Sales", {"invoices": invoices, "parties": parties})

from .models import Bill, BillStatus


def purchases_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "purchase.read"):
        return render(request, "Error", {"status": 403})
    bills = list(Bill.objects.filter(organization=org).values("id", "number", "vendor_number", "date", "status", "total"))
    parties = list(Party.objects.filter(organization=org, type=PartyType.VENDOR).values("id", "name"))
    return render(request, "Purchases", {"bills": bills, "parties": parties})


def purchases_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "purchase.create"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        party = Party.objects.filter(pk=data.get("party_id"), organization=org).first()
        if party:
            Bill.objects.create(organization=org, party=party, number=data.get("number", ""), vendor_number=data.get("vendor_number", ""), date=data.get("date", "2026-01-01"), total=data.get("total", 0))
    bills = list(Bill.objects.filter(organization=org).values("id", "number", "vendor_number", "date", "status", "total"))
    parties = list(Party.objects.filter(organization=org, type=PartyType.VENDOR).values("id", "name"))
    return render(request, "Purchases", {"bills": bills, "parties": parties})
