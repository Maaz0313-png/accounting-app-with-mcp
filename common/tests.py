from django.test import TestCase

# Create your tests here.
from django.test import TestCase
from accounts.models import AuditLog, Membership, Organization, User
from ledger.models import Account, FiscalPeriod, JournalEntry, JournalLine
from .approval_service import decide_approval, request_approval


class ApprovalExecutionTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="approver", email="approver@example.com", password="StrongPassword123!")
        self.org = Organization.objects.create(name="Approval Org", slug="approval-org")
        Membership.objects.create(user=self.user, organization=self.org, role_name="owner")
        self.period = FiscalPeriod.objects.create(organization=self.org, name="FY26", start_date="2026-01-01", end_date="2026-12-31")
        debit = Account.objects.create(organization=self.org, code="1000", name="Cash", type="asset")
        credit = Account.objects.create(organization=self.org, code="3000", name="Capital", type="equity")
        self.entry = JournalEntry.objects.create(organization=self.org, period=self.period, number="J-APPROVAL", date="2026-04-01", created_by=self.user)
        JournalLine.objects.create(entry=self.entry, account=debit, debit="10.00")
        JournalLine.objects.create(entry=self.entry, account=credit, credit="10.00")

    def test_approval_executes_stored_payload_once_and_audits(self):
        request = request_approval(organization=self.org, user=self.user, action="journal.post", payload={"id": self.entry.pk}, idempotency_key="post-1", mcp_client="test-client")
        self.assertEqual(self.entry.status, "draft")
        decided = decide_approval(approval_id=request.pk, organization=self.org, reviewer=self.user, decision="approved")
        self.entry.refresh_from_db()
        self.assertEqual(decided.status, "approved")
        self.assertEqual(decided.result["id"], self.entry.pk)
        self.assertEqual(self.entry.status, "posted")
        self.assertTrue(AuditLog.objects.filter(organization=self.org, action="approval.approved", target_id=str(request.pk)).exists())
        with self.assertRaises(ValueError):
            decide_approval(approval_id=request.pk, organization=self.org, reviewer=self.user, decision="approved")

    def test_rejection_does_not_mutate_journal(self):
        request = request_approval(organization=self.org, user=self.user, action="journal.post", payload={"id": self.entry.pk})
        decide_approval(approval_id=request.pk, organization=self.org, reviewer=self.user, decision="rejected")
        self.entry.refresh_from_db()
        self.assertEqual(self.entry.status, "draft")

    def test_same_idempotency_key_is_rejected(self):
        request_approval(organization=self.org, user=self.user, action="journal.post", payload={"id": self.entry.pk}, idempotency_key="same")
        with self.assertRaisesRegex(ValueError, "idempotency_conflict"):
            request_approval(organization=self.org, user=self.user, action="journal.post", payload={"id": self.entry.pk}, idempotency_key="same")

    def test_locked_period_blocks_approval_execution(self):
        self.period.is_locked = True
        self.period.save(update_fields=["is_locked"])
        request = request_approval(organization=self.org, user=self.user, action="journal.post", payload={"id": self.entry.pk})
        with self.assertRaises(ValueError):
            decide_approval(approval_id=request.pk, organization=self.org, reviewer=self.user, decision="approved")
        request.refresh_from_db()
        self.entry.refresh_from_db()
        self.assertEqual(request.status, "pending")
        self.assertEqual(self.entry.status, "draft")
