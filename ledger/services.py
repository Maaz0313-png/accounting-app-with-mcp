from decimal import Decimal
from django.db import transaction
from django.utils import timezone

from accounts.models import AuditLog


def _totals(entry):
    debit = sum((l.debit for l in entry.lines.all()), Decimal("0"))
    credit = sum((l.credit for l in entry.lines.all()), Decimal("0"))
    return debit, credit


def submit_journal(entry):
    if entry.status != "draft":
        raise ValueError("Only drafts can be submitted")
    entry.status = "submitted"
    entry.save(update_fields=["status", "version"])
    entry.version += 1
    entry.save(update_fields=["version"])


def approve_journal(entry, user):
    if entry.status != "submitted":
        raise ValueError("Only submitted entries can be approved")
    entry.status = "approved"
    entry.save(update_fields=["status"])


def post_journal(entry, user, source="web", org=None):
    if entry.status not in ("draft", "approved", "submitted"):
        raise ValueError("Entry not postable")
    if entry.period.is_locked or entry.period.is_closed:
        raise ValueError("Period is locked/closed")
    debit, credit = _totals(entry)
    if debit != credit:
        raise ValueError("Unbalanced journal")
    if debit == 0:
        raise ValueError("Empty journal")
    with transaction.atomic():
        locked = type(entry).objects.select_for_update().get(pk=entry.pk)
        locked.status = "posted"
        locked.posted_at = timezone.now()
        locked.save(update_fields=["status", "posted_at"])
        AuditLog.objects.create(user=user, organization=org or entry.organization,
                                action="journal.post", target_model="JournalEntry",
                                target_id=str(entry.pk), source=source)
    return locked


def reverse_journal(entry, user, source="web", org=None):
    if entry.status != "posted":
        raise ValueError("Only posted entries can be reversed")
    with transaction.atomic():
        rev = JournalEntry.objects.create(
            organization=entry.organization, period=entry.period,
            number=f"REV-{entry.number}", date=entry.date,
            narration=f"Reversal of {entry.number}", status="posted",
            reversal_of=entry, created_by=user, posted_at=timezone.now())
        for l in entry.lines.all():
            JournalLine.objects.create(entry=rev, account=l.account,
                                     debit=l.credit, credit=l.debit, description=l.description)
        entry.status = "reversed"
        entry.save(update_fields=["status"])
        AuditLog.objects.create(user=user, organization=org or entry.organization,
                                action="journal.reverse", target_model="JournalEntry",
                                target_id=str(entry.pk), source=source)
    return rev