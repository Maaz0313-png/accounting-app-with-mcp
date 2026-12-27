"""Payroll models (PAY-1, C priority)."""
from django.db import models
from django.utils import timezone
from accounts.models import Organization, User
from ledger.models import Account


class Employee(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="employees")
    employee_id = models.CharField(max_length=32)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    cnic = models.CharField(max_length=20, blank=True)  # Pakistan CNIC
    designation = models.CharField(max_length=100, blank=True)
    basic_salary = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    is_active = models.BooleanField(default=True)
    hire_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "employees"
        unique_together = ("organization", "employee_id")

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"


class SalaryComponent(models.Model):
    """Salary parts: basic, allowance, deduction, etc."""
    COMPONENT_TYPE = [
        ("earning", "Earning"),
        ("deduction", "Deduction"),
    ]
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="salary_components")
    name = models.CharField(max_length=100)
    component_type = models.CharField(max_length=16, choices=COMPONENT_TYPE)
    is_percentage = models.BooleanField(default=False)  # if true, value is % of basic
    default_value = models.DecimalField(max_digits=19, decimal_places=4, default=0)

    class Meta:
        db_table = "salary_components"
        unique_together = ("organization", "name")


class TaxSlab(models.Model):
    """Editable tax slabs for withholding tax calculation."""
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="tax_slabs")
    min_amount = models.DecimalField(max_digits=19, decimal_places=4)
    max_amount = models.DecimalField(max_digits=19, decimal_places=4, null=True, blank=True)  # null = unlimited
    rate = models.DecimalField(max_digits=6, decimal_places=4)  # percentage rate
    fixed_amount = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "tax_slabs"
        ordering = ["min_amount"]


class PayRun(models.Model):
    """A pay run for a period."""
    STATUS = [
        ("draft", "Draft"),
        ("calculated", "Calculated"),
        ("paid", "Paid"),
        ("posted", "Posted"),  # journal posted
    ]
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="pay_runs")
    name = models.CharField(max_length=100)
    period_start = models.DateField()
    period_end = models.DateField()
    pay_date = models.DateField()
    status = models.CharField(max_length=16, choices=STATUS, default="draft")
    total_gross = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_deductions = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_net = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    journal_entry = models.ForeignKey("ledger.JournalEntry", on_delete=models.SET_NULL, null=True, blank=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "pay_runs"
        unique_together = ("organization", "name")


class Payslip(models.Model):
    """Individual employee payslip within a pay run."""
    pay_run = models.ForeignKey(PayRun, on_delete=models.CASCADE, related_name="payslips")
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE)
    basic_salary = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_earnings = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    total_deductions = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    net_pay = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    tax_withheld = models.DecimalField(max_digits=19, decimal_places=4, default=0)
    eobi_contribution = models.DecimalField(max_digits=19, decimal_places=4, default=0)  # Pakistan EOBI
    social_security = models.DecimalField(max_digits=19, decimal_places=4, default=0)  # Pakistan SS
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payslips"
        unique_together = ("pay_run", "employee")


class PayslipLine(models.Model):
    """Line items on a payslip."""
    payslip = models.ForeignKey(Payslip, on_delete=models.CASCADE, related_name="lines")
    component = models.ForeignKey(SalaryComponent, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=19, decimal_places=4)

    class Meta:
        db_table = "payslip_lines"