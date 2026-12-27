from datetime import date
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import Membership, Organization, User
from accounts.permissions import seed_permissions
from banking.models import BankAccount, StatementLine, Cheque
from inventory.models import Product, StockMove, Warehouse
from ledger.models import Account, AccountType, FiscalPeriod, JournalEntry, JournalLine
from payroll.models import Employee, PayRun, Payslip, SalaryComponent, TaxSlab
from trade.models import (
    Bill,
    BillLine,
    Allocation,
    Invoice,
    InvoiceLine,
    Party,
    Payment,
    TaxCode,
)


class Command(BaseCommand):
    help = "Create a repeatable demo user, organization, and sample accounting data."

    def add_arguments(self, parser):
        parser.add_argument("--email", default="demo@example.com")
        parser.add_argument("--password", default="DemoPass123!")

    @transaction.atomic
    def handle(self, *args, **options):
        email = options["email"]
        password = options["password"]
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "username": "demo",
                "first_name": "Demo",
                "last_name": "User",
                "is_active": True,
            },
        )
        if created:
            user.set_password(password)
            user.save(update_fields=["password"])

        organization, _ = Organization.objects.get_or_create(
            slug="demo-company",
            defaults={
                "name": "Demo Company",
                "base_currency": "PKR",
                "fiscal_year_start_month": 7,
                "timezone": "Asia/Karachi",
            },
        )
        Membership.objects.get_or_create(
            user=user,
            organization=organization,
            defaults={"role_name": "owner"},
        )
        seed_permissions()

        account_data = [
            ("1000", "Cash at Bank", AccountType.ASSET),
            ("1100", "Accounts Receivable", AccountType.ASSET),
            ("1200", "Inventory", AccountType.ASSET),
            ("2000", "Accounts Payable", AccountType.LIABILITY),
            ("3000", "Owner's Equity", AccountType.EQUITY),
            ("4000", "Sales Revenue", AccountType.INCOME),
            ("5000", "Office Expenses", AccountType.EXPENSE),
        ]
        accounts = {}
        for code, name, account_type in account_data:
            accounts[code], _ = Account.objects.get_or_create(
                organization=organization,
                code=code,
                defaults={"name": name, "type": account_type},
            )

        period, _ = FiscalPeriod.objects.get_or_create(
            organization=organization,
            name="FY2026-27",
            defaults={"start_date": date(2026, 7, 1), "end_date": date(2027, 6, 30)},
        )
        tax_code, _ = TaxCode.objects.get_or_create(
            organization=organization,
            code="GST18",
            defaults={"name": "Sales tax 18%", "rate": Decimal("18.0000"), "effective_from": date(2026, 7, 1)},
        )

        customer, _ = Party.objects.get_or_create(
            organization=organization,
            type="customer",
            name="Northwind Traders",
            defaults={"email": "accounts@northwind.example", "phone": "+92 300 0000001"},
        )
        vendor, _ = Party.objects.get_or_create(
            organization=organization,
            type="vendor",
            name="Karachi Office Supplies",
            defaults={"email": "billing@kos.example", "phone": "+92 300 0000002"},
        )
        customer_two, _ = Party.objects.get_or_create(
            organization=organization,
            type="customer",
            name="Blue Ocean Retail",
            defaults={"email": "accounts@blueocean.example", "phone": "+92 300 0000003"},
        )
        vendor_two, _ = Party.objects.get_or_create(
            organization=organization,
            type="vendor",
            name="Digital Systems Lahore",
            defaults={"email": "billing@dsl.example", "phone": "+92 300 0000004"},
        )

        invoice, _ = Invoice.objects.get_or_create(
            organization=organization,
            number="INV-DEMO-001",
            defaults={
                "party": customer,
                "date": date(2026, 10, 1),
                "due_date": date(2026, 10, 31),
                "status": "sent",
                "subtotal": Decimal("100000.0000"),
                "tax": Decimal("18000.0000"),
                "total": Decimal("118000.0000"),
                "total_base_currency": Decimal("118000.0000"),
            },
        )
        InvoiceLine.objects.get_or_create(
            invoice=invoice,
            description="Consulting services",
            defaults={
                "quantity": Decimal("10.0000"),
                "unit_price": Decimal("10000.0000"),
                "tax_rate": tax_code.rate,
                "amount": Decimal("100000.0000"),
            },
        )
        invoice_two, _ = Invoice.objects.get_or_create(
            organization=organization,
            number="INV-DEMO-002",
            defaults={
                "party": customer_two,
                "date": date(2026, 10, 12),
                "due_date": date(2026, 11, 12),
                "status": "paid",
                "subtotal": Decimal("75000.0000"),
                "tax": Decimal("13500.0000"),
                "total": Decimal("88500.0000"),
                "total_base_currency": Decimal("88500.0000"),
            },
        )
        InvoiceLine.objects.get_or_create(
            invoice=invoice_two,
            description="Software implementation",
            defaults={"quantity": Decimal("1.0000"), "unit_price": Decimal("75000.0000"), "tax_rate": tax_code.rate, "amount": Decimal("75000.0000")},
        )
        payment, _ = Payment.objects.get_or_create(
            organization=organization,
            party=customer,
            reference="RCPT-DEMO-001",
            defaults={"date": date(2026, 10, 20), "amount": Decimal("118000.0000"), "amount_base_currency": Decimal("118000.0000"), "method": "bank_transfer"},
        )
        Allocation.objects.get_or_create(payment=payment, invoice=invoice, defaults={"amount": Decimal("118000.0000")})

        bill, _ = Bill.objects.get_or_create(
            organization=organization,
            number="BILL-DEMO-001",
            defaults={
                "party": vendor,
                "vendor_number": "KOS-4481",
                "date": date(2026, 10, 5),
                "due_date": date(2026, 11, 4),
                "status": "received",
                "subtotal": Decimal("25000.0000"),
                "total": Decimal("25000.0000"),
                "total_base_currency": Decimal("25000.0000"),
            },
        )
        BillLine.objects.get_or_create(
            bill=bill,
            description="Office supplies",
            defaults={
                "quantity": Decimal("1.0000"),
                "unit_price": Decimal("25000.0000"),
                "amount": Decimal("25000.0000"),
            },
        )

        bill_two, _ = Bill.objects.get_or_create(
            organization=organization,
            number="BILL-DEMO-002",
            defaults={"party": vendor_two, "vendor_number": "DSL-2026-21", "date": date(2026, 10, 14), "due_date": date(2026, 11, 13), "status": "received", "subtotal": Decimal("42000.0000"), "total": Decimal("42000.0000"), "total_base_currency": Decimal("42000.0000")},
        )
        BillLine.objects.get_or_create(bill=bill_two, description="Server hosting", defaults={"quantity": Decimal("1.0000"), "unit_price": Decimal("42000.0000"), "amount": Decimal("42000.0000")})

        bank, _ = BankAccount.objects.get_or_create(
            organization=organization,
            name="Demo Business Account",
            defaults={
                "account_number": "****1234",
                "bank_name": "Demo Bank",
                "currency": "PKR",
                "gl_account": accounts["1000"],
                "opening_balance": Decimal("500000.0000"),
            },
        )
        StatementLine.objects.get_or_create(
            bank_account=bank,
            date=date(2026, 10, 2),
            description="Customer receipt - Northwind Traders",
            defaults={"amount": Decimal("118000.0000"), "reference": "TRX-DEMO-001"},
        )

        StatementLine.objects.get_or_create(
            bank_account=bank,
            date=date(2026, 10, 18),
            description="Vendor payment - Digital Systems Lahore",
            defaults={"amount": Decimal("-42000.0000"), "reference": "TRX-DEMO-002"},
        )
        Cheque.objects.get_or_create(bank_account=bank, number="CHQ-DEMO-001", defaults={"payee": "Karachi Office Supplies", "amount": Decimal("25000.0000"), "date": date(2026, 10, 25), "status": "issued"})

        warehouse, _ = Warehouse.objects.get_or_create(
            organization=organization,
            code="MAIN",
            defaults={"name": "Main Warehouse"},
        )
        product, _ = Product.objects.get_or_create(
            organization=organization,
            sku="DEMO-CHAIR-001",
            defaults={"name": "Ergonomic Office Chair", "unit": "pcs", "cost_method": "avg", "reorder_point": Decimal("5.0000")},
        )
        product_two, _ = Product.objects.get_or_create(
            organization=organization,
            sku="DEMO-LAPTOP-001",
            defaults={"name": "Business Laptop", "unit": "pcs", "cost_method": "fifo", "reorder_point": Decimal("3.0000")},
        )
        StockMove.objects.get_or_create(
            organization=organization,
            product=product,
            warehouse=warehouse,
            type="in",
            date=date(2026, 10, 1),
            defaults={"quantity": Decimal("20.0000"), "unit_cost": Decimal("12000.0000")},
        )
        StockMove.objects.get_or_create(
            organization=organization,
            product=product_two,
            warehouse=warehouse,
            type="in",
            date=date(2026, 10, 3),
            defaults={"quantity": Decimal("8.0000"), "unit_cost": Decimal("180000.0000")},
        )

        Employee.objects.get_or_create(
            organization=organization,
            employee_id="EMP-DEMO-001",
            defaults={
                "first_name": "Ayesha",
                "last_name": "Khan",
                "email": "ayesha.khan@example.com",
                "designation": "Finance Officer",
                "basic_salary": Decimal("85000.0000"),
                "hire_date": date(2025, 4, 1),
            },
        )

        Employee.objects.get_or_create(
            organization=organization,
            employee_id="EMP-DEMO-002",
            defaults={"first_name": "Bilal", "last_name": "Ahmed", "email": "bilal.ahmed@example.com", "designation": "Accountant", "basic_salary": Decimal("65000.0000"), "hire_date": date(2025, 8, 15)},
        )
        SalaryComponent.objects.get_or_create(organization=organization, name="House Rent Allowance", defaults={"component_type": "earning", "is_percentage": True, "default_value": Decimal("20.0000")})
        TaxSlab.objects.get_or_create(organization=organization, min_amount=Decimal("0.0000"), effective_from=date(2026, 7, 1), defaults={"max_amount": Decimal("600000.0000"), "rate": Decimal("0.0000"), "fixed_amount": Decimal("0.0000")})
        PayRun.objects.get_or_create(organization=organization, name="October 2026 Payroll", defaults={"period_start": date(2026, 10, 1), "period_end": date(2026, 10, 31), "pay_date": date(2026, 10, 31), "status": "calculated", "total_gross": Decimal("150000.0000"), "total_deductions": Decimal("15000.0000"), "total_net": Decimal("135000.0000"), "created_by": user})

        journal, _ = JournalEntry.objects.get_or_create(
            organization=organization,
            number="JRN-DEMO-001",
            defaults={
                "period": period,
                "date": date(2026, 10, 1),
                "narration": "Opening demo bank balance",
                "status": "draft",
                "created_by": user,
            },
        )
        JournalLine.objects.get_or_create(
            entry=journal,
            account=accounts["1000"],
            defaults={"debit": Decimal("500000.0000"), "credit": Decimal("0.0000"), "description": "Opening bank balance"},
        )
        JournalLine.objects.get_or_create(
            entry=journal,
            account=accounts["3000"],
            defaults={"debit": Decimal("0.0000"), "credit": Decimal("500000.0000"), "description": "Opening equity"},
        )

        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write(f"Login: {email}")
        self.stdout.write(f"Organization: {organization.name} ({organization.slug})")
        if created:
            self.stdout.write(f"Password: {password}")
        else:
            self.stdout.write("Existing user password was left unchanged.")
