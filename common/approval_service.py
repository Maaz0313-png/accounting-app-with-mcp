"""Shared, transactional execution for approval-gated accounting actions."""
from django.db import transaction
from django.utils import timezone

from accounts.models import AuditLog
from ledger.models import JournalEntry
from ledger.services import post_journal, reverse_journal
from .models import ApprovalRequest


def request_approval(*, organization, user, action, payload, idempotency_key="", mcp_client="", audit_context=None):
    """Persist an immutable proposal. Reusing a key is an explicit conflict."""
    with transaction.atomic():
        if idempotency_key:
            prior = ApprovalRequest.objects.select_for_update().filter(
                organization=organization, requested_by=user, idempotency_key=idempotency_key
            ).first()
            if prior:
                raise ValueError(f"idempotency_conflict:{prior.pk}")
        approval = ApprovalRequest.objects.create(
            organization=organization, requested_by=user, action=action,
            payload=payload, idempotency_key=idempotency_key,
            mcp_client=mcp_client, audit_context=audit_context or {},
        )
        AuditLog.objects.create(
            user=user, organization=organization, action="approval.request",
            target_model="ApprovalRequest", target_id=str(approval.pk),
            after={"action": action, "payload": payload, "status": "pending"},
            source="mcp" if mcp_client else "web", agent_client=mcp_client,
            ip_address=(audit_context or {}).get("ip_address") or None,
        )
        return approval


def _execute(approval, reviewer):
    """Execute only registered actions, using the stored payload verbatim."""
    payload = approval.payload
    if approval.action == "journal.post":
        entry = JournalEntry.objects.select_for_update().get(
            pk=payload["id"], organization=approval.organization
        )
        posted = post_journal(entry, reviewer, source="mcp" if approval.mcp_client else "web", org=approval.organization)
        return {"id": posted.pk, "status": posted.status}
    if approval.action == "journal.reverse":
        entry = JournalEntry.objects.select_for_update().get(
            pk=payload["id"], organization=approval.organization
        )
        reversed_entry = reverse_journal(entry, reviewer, source="mcp" if approval.mcp_client else "web", org=approval.organization)
        return {"id": reversed_entry.pk, "status": reversed_entry.status}
    raise ValueError("Unsupported approval action")


def decide_approval(*, approval_id, organization, reviewer, decision):
    if decision not in {"approved", "rejected", "cancelled"}:
        raise ValueError("Invalid approval decision")
    with transaction.atomic():
        approval = ApprovalRequest.objects.select_for_update().get(pk=approval_id, organization=organization)
        if approval.status != "pending":
            raise ValueError("Approval request is no longer pending")
        before = {"status": approval.status}
        if decision == "approved":
            result = _execute(approval, reviewer)
            approval.result = result
        else:
            result = {}
        approval.status = decision
        approval.reviewed_by = reviewer
        approval.reviewed_at = timezone.now()
        approval.save(update_fields=["status", "reviewed_by", "reviewed_at", "result"])
        AuditLog.objects.create(
            user=reviewer, organization=organization, action=f"approval.{decision}",
            target_model="ApprovalRequest", target_id=str(approval.pk),
            before=before, after={"status": decision, "result": result},
            source="mcp" if approval.mcp_client else "web", agent_client=approval.mcp_client,
            ip_address=approval.audit_context.get("ip_address") or None,
        )
        return approval
