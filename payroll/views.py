"""Payroll API views (PAY-1)."""
from django.http import JsonResponse
from django.views import View
from django.shortcuts import get_object_or_404
import json

from .models import Employee, SalaryComponent, TaxSlab, PayRun, Payslip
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


class EmployeeListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        employees = Employee.objects.filter(organization=org, is_active=True).values(
            "id", "employee_id", "first_name", "last_name", "email", "designation", "basic_salary"
        )
        return JsonResponse({"employees": list(employees)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        employee = Employee.objects.create(
            organization=org,
            employee_id=data["employee_id"],
            first_name=data["first_name"],
            last_name=data["last_name"],
            email=data.get("email", ""),
            cnic=data.get("cnic", ""),
            designation=data.get("designation", ""),
            basic_salary=data.get("basic_salary", 0),
            hire_date=data["hire_date"],
        )
        return JsonResponse({"id": employee.id, "employee_id": employee.employee_id})


class PayRunListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        pay_runs = PayRun.objects.filter(organization=org).values(
            "id", "name", "period_start", "period_end", "pay_date", "status", "total_gross", "total_net"
        ).order_by("-period_end")[:50]
        return JsonResponse({"pay_runs": list(pay_runs)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        pay_run = PayRun.objects.create(
            organization=org,
            name=data["name"],
            period_start=data["period_start"],
            period_end=data["period_end"],
            pay_date=data["pay_date"],
            created_by=request.user if request.user.is_authenticated else None,
        )
        return JsonResponse({"id": pay_run.id, "name": pay_run.name, "status": pay_run.status})


class TaxSlabListAPI(View):
    def get(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        slabs = TaxSlab.objects.filter(organization=org).values(
            "id", "min_amount", "max_amount", "rate", "fixed_amount", "effective_from", "effective_to"
        ).order_by("min_amount")
        return JsonResponse({"tax_slabs": list(slabs)})

    def post(self, request):
        org = _require_org(request)
        if isinstance(org, JsonResponse):
            return org
        data = json.loads(request.body)
        slab = TaxSlab.objects.create(
            organization=org,
            min_amount=data["min_amount"],
            max_amount=data.get("max_amount"),
            rate=data["rate"],
            fixed_amount=data.get("fixed_amount", 0),
            effective_from=data["effective_from"],
            effective_to=data.get("effective_to"),
        )
        return JsonResponse({"id": slab.id, "min_amount": str(slab.min_amount), "rate": str(slab.rate)})