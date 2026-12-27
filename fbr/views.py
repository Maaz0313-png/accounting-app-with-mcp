"""FBR digital invoicing adapter views."""
from django.http import JsonResponse
from django.views import View
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import transaction
import json

from .models import FbrSubmission
from trade.models import Invoice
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


class FbrSubmitAPI(View):
    """Queue an invoice for FBR submission (FBR-1, FBR-3)."""
    def post(self, request, invoice_id):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        invoice = get_object_or_404(Invoice, pk=invoice_id, organization=org)
        # Idempotency: never duplicate (FBR-3)
        existing = FbrSubmission.objects.filter(invoice=invoice).first()
        if existing and existing.status in ("queued", "submitted"):
            return JsonResponse({
                "id": existing.id,
                "status": existing.status,
                "fbr_invoice_number": existing.fbr_invoice_number,
                "message": "Already queued or submitted",
            })
        with transaction.atomic():
            submission = FbrSubmission.objects.create(
                organization=org,
                invoice=invoice,
                status="queued",
                attempts=0,
            )
        # Queue for async processing (Celery)
        try:
            from fbr.tasks import submit_to_fbr
            submit_to_fbr.delay(submission.id)
        except ImportError:
            # Celery not configured; mark for manual processing
            pass
        return JsonResponse({
            "id": submission.id,
            "status": "queued",
            "message": "Submission queued for FBR",
        })


class FbrSubmissionListAPI(View):
    """List FBR submissions for an organization (FBR-3: failed items visible)."""
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        submissions = FbrSubmission.objects.filter(organization=org).select_related("invoice").values(
            "id", "invoice__number", "status", "fbr_invoice_number", "attempts", "last_error", "created_at", "updated_at"
        ).order_by("-created_at")
        return JsonResponse({"submissions": list(submissions)})


class FbrSandboxToggleAPI(View):
    """Sandbox vs production toggle (FBR-2)."""
    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        sandbox = data.get("sandbox", True)
        org.fbr_sandbox = sandbox
        org.save(update_fields=["fbr_sandbox"])
        return JsonResponse({"sandbox": org.fbr_sandbox})