from django.db import models
from accounts.models import Organization
from trade.models import Invoice


class FbrSubmission(models.Model):
    STATUS = [("queued", "Queued"), ("submitted", "Submitted"), ("failed", "Failed")]
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="fbr_submissions")
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="fbr_submissions")
    status = models.CharField(max_length=16, choices=STATUS, default="queued")
    fbr_invoice_number = models.CharField(max_length=64, blank=True)
    qr_code = models.TextField(blank=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "fbr_submissions"
