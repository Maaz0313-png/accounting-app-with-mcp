from decimal import Decimal
from django.test import TestCase
from django.utils import timezone

from accounts.models import Organization, User
from .models import Account, AccountType, FiscalPeriod, JournalEntry, JournalLine
from .services import post_journal


class PostingRulesTest(TestCase):
    def setUp(self):
        self.org = Organization.objects.create(name="Org", slug="org")
        self.user = User.objects.create_user(username="u", email="u@x.com", password="pass12345678")
        self.period = FiscalPeriod.objects.create(organization=self.org, name="FY", start_date="2026-01-01", end_date="2026-12-31")
        self.cash = Account.objects.create(organization=self.org, code="1000", name="Cash", type=AccountType.ASSET)
        self.rev = Account.objects.create(organization=self.org, code="4000", name="Revenue", type=AccountType.INCOME)

    def test_unbalanced_cannot_post(self):
        e = JournalEntry.objects.create(organization=self.org, period=self.period, number="J1", date="2026-01-02", narration="x")
        JournalLine.objects.create(entry=e, account=self.cash, debit=Decimal("100"), credit=Decimal("0"))
        JournalLine.objects.create(entry=e, account=self.rev, debit=Decimal("0"), credit=Decimal("50"))
        with self.assertRaises(ValueError):
            post_journal(e, self.user, org=self.org)

    def test_balanced_posts(self):
        e = JournalEntry.objects.create(organization=self.org, period=self.period, number="J2", date="2026-01-02", narration="x")
        JournalLine.objects.create(entry=e, account=self.cash, debit=Decimal("100"), credit=Decimal("0"))
        JournalLine.objects.create(entry=e, account=self.rev, debit=Decimal("0"), credit=Decimal("100"))
        posted = post_journal(e, self.user, org=self.org)
        self.assertEqual(posted.status, "posted")