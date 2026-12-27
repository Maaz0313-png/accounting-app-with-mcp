from django.db import models

from accounts.models import Organization


class AccountType(models.TextChoices):
    ASSET = "asset", "Asset"
    LIABILITY = "liability", "Liability"
    EQUITY = "equity", "Equity"
    INCOME = "income", "Income"
    EXPENSE = "expense", "Expense"


class Account(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="accounts")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=200)
    type = models.CharField(max_length=16, choices=AccountType.choices)
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="children")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "accounts"
        unique_together = ("organization", "code")
        ordering = ["code"]


class ExchangeRate(models.Model):
    """Stored exchange rates for multi-currency documents (CUR-1)."""
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="exchange_rates")
    from_currency = models.CharField(max_length=3, default="PKR")
    to_currency = models.CharField(max_length=3, default="PKR")
    rate = models.DecimalField(max_digits=19, decimal_places=6)  # 1 from_currency = rate to_currency
    date = models.DateField()
    source = models.CharField(max_length=64, default="manual")  # manual, openexchangerates, etc.

    class Meta:
        db_table = "exchange_rates"
        unique_together = ("organization", "from_currency", "to_currency", "date")
        ordering = ["-date"]


class FiscalPeriod(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="fiscal_periods")
    name = models.CharField(max_length=64)
    start_date = models.DateField()
    end_date = models.DateField()
    is_locked = models.BooleanField(default=False)
    is_closed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "fiscal_periods"
        unique_together = ("organization", "name")
        ordering = ["start_date"]


class JournalStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SUBMITTED = "submitted", "Submitted"
    APPROVED = "approved", "Approved"
    POSTED = "posted", "Posted"
    REVERSED = "reversed", "Reversed"


class JournalEntry(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="journals")
    period = models.ForeignKey(FiscalPeriod, on_delete=models.PROTECT, related_name="journals")
    number = models.CharField(max_length=32)
    date = models.DateField()
    narration = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=JournalStatus.choices, default=JournalStatus.DRAFT)
    reversal_of = models.ForeignKey("self", on_delete=models.PROTECT, null=True, blank=True, related_name="reversals")
    created_by = models.ForeignKey("accounts.User", on_delete=models.SET_NULL, null=True, related_name="created_journals")
    created_at = models.DateTimeField(auto_now_add=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "journal_entries"
        unique_together = ("organization", "number")
        ordering = ["-date", "-id"]


class JournalLine(models.Model):
    entry = models.ForeignKey(JournalEntry, on_delete=models.CASCADE, related_name="lines")
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name="journal_lines")
    debit = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    credit = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        db_table = "journal_lines"