from inertia import render

from accounts.models import Organization
from accounts.permissions import has_permission
from .models import Product, Warehouse


def _org(request):
    oid = request.session.get("org_id")
    return Organization.objects.filter(pk=oid).first() if oid else None


def inventory_index(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "inventory.read"):
        return render(request, "Error", {"status": 403})
    products = list(Product.objects.filter(organization=org).values("id", "sku", "name", "unit", "cost_method", "reorder_point"))
    warehouses = list(Warehouse.objects.filter(organization=org).values("id", "name", "code"))
    return render(request, "Inventory", {"products": products, "warehouses": warehouses})


def inventory_create(request):
    org = _org(request)
    if not org or not has_permission(request.user, org, "inventory.create"):
        return render(request, "Error", {"status": 403})
    if request.method == "POST":
        data = request.POST
        Product.objects.create(organization=org, sku=data.get("sku", ""), name=data.get("name", ""), unit=data.get("unit", "pcs"), cost_method=data.get("cost_method", "avg"), reorder_point=data.get("reorder_point", 0))
    products = list(Product.objects.filter(organization=org).values("id", "sku", "name", "unit", "cost_method", "reorder_point"))
    warehouses = list(Warehouse.objects.filter(organization=org).values("id", "name", "code"))
    return render(request, "Inventory", {"products": products, "warehouses": warehouses})