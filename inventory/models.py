from django.db import models
from accounts.models import Organization


class Product(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="products")
    sku = models.CharField(max_length=64)
    name = models.CharField(max_length=200)
    unit = models.CharField(max_length=16, default="pcs")
    cost_method = models.CharField(max_length=8, choices=[("avg", "Average"), ("fifo", "FIFO")], default="avg")
    reorder_point = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "products"
        unique_together = ("organization", "sku")


class Warehouse(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="warehouses")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=32)

    class Meta:
        db_table = "warehouses"
        unique_together = ("organization", "code")


class StockMove(models.Model):
    MOVE_TYPES = [("in", "In"), ("out", "Out"), ("transfer", "Transfer"), ("adjustment", "Adjustment")]
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="stock_moves")
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name="moves")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, related_name="moves")
    to_warehouse = models.ForeignKey(Warehouse, on_delete=models.PROTECT, null=True, blank=True, related_name="incoming_moves")
    type = models.CharField(max_length=16, choices=MOVE_TYPES)
    quantity = models.DecimalField(max_digits=19, decimal_places=4)
    unit_cost = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stock_moves"
