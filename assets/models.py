from django.db import models
from accounts.models import Organization
from ledger.models import Account


class Asset(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="assets")
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=64, blank=True)
    acquisition_date = models.DateField()
    cost = models.DecimalField(max_digits=19, decimal_places=4)
    salvage_value = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    useful_life_months = models.PositiveIntegerField()
    method = models.CharField(max_length=16, choices=[("sl", "Straight-line"), ("db", "Declining-balance")], default="sl")
    asset_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="assets")
    accum_dep_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="accum_dep_assets")
    dep_expense_account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="dep_expense_assets")
    disposed_at = models.DateField(null=True, blank=True)
    disposal_proceeds = models.DecimalField(max_digits=19, decimal_places=4, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "assets"


class Budget(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="budgets")
    account = models.ForeignKey(Account, on_delete=models.CASCADE, related_name="budgets")
    period = models.ForeignKey("ledger.FiscalPeriod", on_delete=models.CASCADE, related_name="budgets")
    amount = models.DecimalField(max_digits=19, decimal_places=4)

    class Meta:
        db_table = "budgets"
        unique_together = ("organization", "account", "period")
