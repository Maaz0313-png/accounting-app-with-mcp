import json
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

from django.conf import settings
from django.test import Client, RequestFactory, TestCase
from django.utils import timezone
from oauth2_provider.models import AccessToken, Application

from accounts.models import Membership, Organization, User
from ledger.models import Account, AccountType
from .oauth import OrganizationAuthorizationView


class MCPBearerTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="mcp-user",
			email="mcp@example.com",
			password="ValidPassword123!",
		)
		self.organization = Organization.objects.create(name="MCP Org", slug="mcp-org")
		Membership.objects.create(user=self.user, organization=self.organization, role_name="owner")
		Account.objects.create(
			organization=self.organization,
			code="1000",
			name="Cash at Bank",
			type=AccountType.ASSET,
		)
		self.application = Application.objects.create(
			user=self.user,
			name="MCP test client",
			client_type="confidential",
			authorization_grant_type="password",
		)
		self.token = AccessToken.objects.create(
			user=self.user,
			application=self.application,
			token="mcp-test-token",
			expires=timezone.now() + timedelta(minutes=5),
			scope=f"acct:read org:{self.organization.pk}",
			resource=[settings.MCP_RESOURCE_URI],
		)
		self.headers = {
			"HTTP_AUTHORIZATION": "Bearer mcp-test-token",
			"HTTP_MCP_PROTOCOL_VERSION": "2026-07-28",
		}

	def test_bearer_only_calls_use_token_org(self):
		tools_response = Client().get("/mcp/", **self.headers)
		self.assertEqual(tools_response.status_code, 200)
		tools = {tool["name"] for tool in tools_response.json()["tools"]}
		self.assertIn("whoami", tools)
		self.assertIn("search_accounts", tools)
		self.assertNotIn("create_journal_draft", tools)

		response = Client().post(
			"/mcp/",
			data=json.dumps({
				"jsonrpc": "2.0",
				"id": 1,
				"method": "tools/call",
				"params": {"name": "whoami", "arguments": {}},
			}),
			content_type="application/json",
			**self.headers,
		)
		self.assertEqual(response.status_code, 200)
		result = response.json()["result"]["structuredContent"]
		self.assertEqual(result["organization"], self.organization.name)

	def test_protected_resource_metadata_matches_token_audience(self):
		response = Client().get("/.well-known/oauth-protected-resource")
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.json()["resource"], settings.MCP_RESOURCE_URI)

	def test_wrong_audience_and_missing_scope_are_rejected(self):
		self.token.resource = ["https://other.example/mcp"]
		self.token.save(update_fields=["resource"])
		response = Client().get("/mcp/", **self.headers)
		self.assertEqual(response.status_code, 401)

		self.token.resource = [settings.MCP_RESOURCE_URI]
		self.token.scope = f"org:{self.organization.pk}"
		self.token.save(update_fields=["resource", "scope"])
		response = Client().post(
			"/mcp/",
			data=json.dumps({
				"jsonrpc": "2.0",
				"id": 1,
				"method": "tools/call",
				"params": {"name": "search_accounts", "arguments": {"q": "Cash"}},
			}),
			content_type="application/json",
			**self.headers,
		)
		self.assertEqual(response.status_code, 403)


class OrganizationAuthorizationTests(TestCase):
	def test_authorization_consent_binds_selected_organization_scope(self):
		user = User.objects.create_user(username="grant-user", email="grant@example.com", password="ValidPassword123!")
		organization = Organization.objects.create(name="Grant Org", slug="grant-org")
		Membership.objects.create(user=user, organization=organization, role_name="owner")
		application = Application.objects.create(
			user=user,
			name="Grant test client",
			client_type="confidential",
			authorization_grant_type="authorization-code",
			redirect_uris="https://client.example/callback",
		)
		view = OrganizationAuthorizationView()
		view.request = RequestFactory().post("/o/authorize/")
		view.request.user = user
		view.request.session = {"org_id": organization.pk}
		view.create_authorization_response = Mock(return_value=("https://client.example/callback?code=test", {}, "", 302))
		view.redirect = Mock(return_value=None)
		form = SimpleNamespace(cleaned_data={
			"client_id": application.client_id,
			"redirect_uri": "https://client.example/callback",
			"response_type": "code",
			"state": "state",
			"scope": f"acct:read org:999",
			"allow": True,
		})

		view.form_valid(form)

		self.assertEqual(
			view.create_authorization_response.call_args.kwargs["scopes"],
			f"acct:read org:{organization.pk}",
		)
