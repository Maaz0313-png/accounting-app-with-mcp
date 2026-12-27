from django.http import JsonResponse
from django.views import View
import json

from .models import Product, Warehouse, StockMove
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


class ProductListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        products = Product.objects.filter(organization=org).values(
            "id", "sku", "name", "unit", "cost_method", "reorder_point"
        )
        return JsonResponse({"products": list(products)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        product = Product.objects.create(
            organization=org,
            sku=data["sku"],
            name=data["name"],
            unit=data.get("unit", "pcs"),
            cost_method=data.get("cost_method", "avg"),
            reorder_point=data.get("reorder_point", 0),
        )
        return JsonResponse({"id": product.id, "sku": product.sku, "name": product.name})


class WarehouseListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        warehouses = Warehouse.objects.filter(organization=org).values("id", "name", "code")
        return JsonResponse({"warehouses": list(warehouses)})


class StockMoveListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        moves = StockMove.objects.filter(organization=org).values(
            "id", "product__sku", "product__name", "warehouse__name", "type", "quantity", "unit_cost", "date"
        ).order_by("-date")[:100]
        return JsonResponse({"stock_moves": list(moves)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        move = StockMove.objects.create(
            organization=org,
            product_id=data["product_id"],
            warehouse_id=data["warehouse_id"],
            to_warehouse_id=data.get("to_warehouse_id"),
            type=data["type"],
            quantity=data["quantity"],
            unit_cost=data.get("unit_cost", 0),
            date=data["date"],
        )
        return JsonResponse({"id": move.id, "type": move.type, "quantity": str(move.quantity)})