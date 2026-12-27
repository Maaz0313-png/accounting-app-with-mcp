from django.db import models
from accounts.models import Organization
from ledger.models import Account


class PartyType(models.TextChoices):
    CUSTOMER = "customer", "Customer"
    VENDOR = "vendor", "Vendor"


class Party(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="parties")
    type = models.CharField(max_length=16, choices=PartyType.choices)
    name = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    tax_number = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "parties"


class InvoiceStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    SENT = "sent", "Sent"
    PAID = "paid", "Paid"
    VOID = "void", "Void"


class Invoice(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="invoices")
    party = models.ForeignKey(Party, on_delete=models.PROTECT, related_name="invoices")
    number = models.CharField(max_length=32)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=InvoiceStatus.choices, default=InvoiceStatus.DRAFT)
    currency = models.CharField(max_length=3, default="PKR")  # CUR-1
    exchange_rate = models.DecimalField(max_digits=19, decimal_places=6, default=1)
    subtotal = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    tax = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_base_currency = models.DecimalField(max_digits=19, decimal_places=4, default=0)  # realized in base
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "invoices"
        unique_together = ("organization", "number")


class InvoiceLine(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=19, decimal_places=4, default=1)
    unit_price = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=19, decimal_places=4, default=0)

    class Meta:
        db_table = "invoice_lines"


class Payment(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="payments")
    party = models.ForeignKey(Party, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField()
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="PKR")  # CUR-1
    exchange_rate = models.DecimalField(max_digits=19, decimal_places=6, default=1)
    amount_base_currency = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    method = models.CharField(max_length=32, blank=True)
    reference = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payments"


class Allocation(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE, related_name="allocations")
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="allocations")
    amount = models.DecimalField(max_digits=19, decimal_places=4)

    class Meta:
        db_table = "allocations"


class TaxCode(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="tax_codes")
    code = models.CharField(max_length=32)
    name = models.CharField(max_length=100)
    rate = models.DecimalField(max_digits=6, decimal_places=4)
    inclusive = models.BooleanField(default=False)
    withholding = models.BooleanField(default=False)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "tax_codes"
        unique_together = ("organization", "code")


class BillStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    RECEIVED = "received", "Received"
    PAID = "paid", "Paid"
    VOID = "void", "Void"


class Bill(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="bills")
    party = models.ForeignKey(Party, on_delete=models.PROTECT, related_name="bills")
    number = models.CharField(max_length=32)
    vendor_number = models.CharField(max_length=64, blank=True)
    date = models.DateField()
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=BillStatus.choices, default=BillStatus.DRAFT)
    currency = models.CharField(max_length=3, default="PKR")  # CUR-1
    exchange_rate = models.DecimalField(max_digits=19, decimal_places=6, default=1)
    subtotal = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    tax = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_base_currency = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "bills"
        unique_together = ("organization", "number")


class BillLine(models.Model):
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="lines")
    description = models.CharField(max_length=255)
    quantity = models.DecimalField(max_digits=19, decimal_places=4, default=1)
    unit_price = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    tax_rate = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    amount = models.DecimalField(max_digits=19, decimal_places=4, default=0)

    class Meta:
        db_table = "bill_lines"
