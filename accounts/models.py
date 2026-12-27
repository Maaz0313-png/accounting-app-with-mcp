from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    email = models.EmailField(unique=True)
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = models.CharField(max_length=64, blank=True)
    failed_login_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        db_table = "users"


class Organization(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    base_currency = models.CharField(max_length=3, default="PKR")
    fiscal_year_start_month = models.PositiveSmallIntegerField(default=7)
    timezone = models.CharField(max_length=64, default="Asia/Karachi")
    tax_number = models.CharField(max_length=64, blank=True)
    logo = models.FileField(upload_to="org_logos/", null=True, blank=True)
    fbr_sandbox = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "organizations"


class Permission(models.Model):
    code = models.CharField(max_length=64, unique=True)
    description = models.CharField(max_length=200, blank=True)

    class Meta:
        db_table = "permissions"


class Role(models.Model):
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="roles")
    name = models.CharField(max_length=64)
    permissions = models.ManyToManyField(Permission, blank=True)
    is_system = models.BooleanField(default=False)

    class Meta:
        db_table = "roles"
        unique_together = ("organization", "name")


class Membership(models.Model):
    ROLE_CHOICES = [
        ("owner", "Owner"), ("admin", "Admin"), ("accountant", "Accountant"),
        ("bookkeeper", "Bookkeeper"), ("sales", "Sales"), ("purchasing", "Purchasing"),
        ("auditor", "Auditor"),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="memberships")
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, related_name="memberships")
    role = models.ForeignKey(Role, on_delete=models.SET_NULL, null=True, blank=True)
    role_name = models.CharField(max_length=32, choices=ROLE_CHOICES, default="bookkeeper")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "memberships"
        unique_together = ("user", "organization")


class AuditLog(models.Model):
    SOURCE_CHOICES = [("web", "web"), ("mcp", "mcp")]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    organization = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=64)
    target_model = models.CharField(max_length=64, blank=True)
    target_id = models.CharField(max_length=64, blank=True)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    source = models.CharField(max_length=8, choices=SOURCE_CHOICES, default="web")
    agent_client = models.CharField(max_length=128, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "audit_logs"
        ordering = ["-created_at"]