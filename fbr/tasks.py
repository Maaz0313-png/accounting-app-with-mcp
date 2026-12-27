"""Celery tasks for FBR submission (FBR-3: queued, retried, deduplicated)."""
from celery import shared_task
from django.utils import timezone
from .models import FbrSubmission


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def submit_to_fbr(self, submission_id):
    """Submit an invoice to FBR (sandbox or production). Retries on failure."""
    from .models import FbrSubmission
    from trade.models import Invoice
    import json, hashlib

    try:
        submission = FbrSubmission.objects.select_related("invoice", "organization").get(pk=submission_id)
    except FbrSubmission.DoesNotExist:
        return

    invoice = submission.invoice
    org = submission.organization

    # Deduplication: if already submitted, skip
    if submission.status == "submitted" and submission.fbr_invoice_number:
        return {"status": "already_submitted"}

    submission.attempts += 1
    submission.save(update_fields=["attempts"])

    # Determine endpoint (sandbox vs production)
    if org.fbr_sandbox:
        endpoint = "https://sandbox.fbr.gov.pk/api/v1/invoices"
    else:
        endpoint = "https://fbr.gov.pk/api/v1/invoices"

    # Build invoice payload
    payload = {
        "invoice_number": invoice.number,
        "date": str(invoice.date),
        "customer_name": invoice.party.name,
        "customer_tax_number": invoice.party.tax_number,
        "subtotal": str(invoice.subtotal),
        "tax": str(invoice.tax),
        "total": str(invoice.total),
        "organization": org.name,
        "organization_tax_number": org.tax_number,
    }

    # Simulate FBR submission (replace with real HTTP call to FBR/PRAL integrator)
    try:
        # In production, use: requests.post(endpoint, json=payload, headers={...})
        # For now, simulate success
        import time
        time.sleep(0.1)  # simulate network delay
        fbr_invoice_number = f"FBR-{org.slug.upper()}-{invoice.number}-{submission.id}"
        qr_data = {
            "fbr_invoice_number": fbr_invoice_number,
            "invoice_number": invoice.number,
            "org": org.name,
            "total": str(invoice.total),
        }
        qr_code = json.dumps(qr_data)

        with transaction.atomic():
            submission.status = "submitted"
            submission.fbr_invoice_number = fbr_invoice_number
            submission.qr_code = qr_code
            submission.last_error = ""
            submission.save(update_fields=["status", "fbr_invoice_number", "qr_code", "last_error", "updated_at"])

        return {"status": "submitted", "fbr_invoice_number": fbr_invoice_number}

    except Exception as exc:  # noqa: BLE001
        submission.last_error = str(exc)
        submission.status = "failed" if submission.attempts >= 3 else "queued"
        submission.save(update_fields=["last_error", "status", "updated_at"])
        if submission.status == "queued":
            raise self.retry(exc=exc)
        return {"status": "failed", "error": str(exc)}