from django.db import models
from accounts.models import Organization
from ledger.models import Account


class BankAccount(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="bank_accounts")
    name = models.CharField(max_length=100)
    account_number = models.CharField(max_length=64, blank=True)
    bank_name = models.CharField(max_length=100, blank=True)
    currency = models.CharField(max_length=3, default="PKR")
    gl_account = models.ForeignKey(Account, on_delete=models.PROTECT)
    opening_balance = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bank_accounts"


class StatementLine(models.Model):
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="statement_lines")
    date = models.DateField()
    description = models.CharField(max_length=255)
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    reference = models.CharField(max_length=64, blank=True)
    matched = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "statement_lines"
        ordering = ["date", "id"]


class Cheque(models.Model):
    bank_account = models.ForeignKey(BankAccount, on_delete=models.CASCADE, related_name="cheques")
    number = models.CharField(max_length=32)
    payee = models.CharField(max_length=200)
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    date = models.DateField()
    status = models.CharField(max_length=16, default="issued")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "cheques"
