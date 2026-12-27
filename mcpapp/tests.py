import json
import base64
import hashlib
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import Mock

from django.conf import settings
from django.test import Client, RequestFactory, TestCase, TransactionTestCase
from django.utils import timezone
from oauth2_provider.models import AccessToken, Application
from oauth2_provider.models import Grant
from starlette.testclient import TestClient

from accounts.models import Membership, Organization, User
from ledger.models import Account, AccountType
from trade.models import Party, Invoice, Bill
from ledgermcp.asgi import application as asgi_application
from .oauth import OrganizationAuthorizationView


class MCPProtocolTests(TransactionTestCase):
	@classmethod
	def setUpClass(cls):
		super().setUpClass()
		cls.http = TestClient(asgi_application, base_url=settings.SITE_URL)
		cls.http.__enter__()

	@classmethod
	def tearDownClass(cls):
		cls.http.__exit__(None, None, None)
		super().tearDownClass()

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
		customer = Party.objects.create(organization=self.organization, type="customer", name="Test Customer")
		vendor = Party.objects.create(organization=self.organization, type="vendor", name="Test Vendor")
		Invoice.objects.create(
			organization=self.organization,
			party=customer,
			number="INV-MCP-001",
			date="2026-10-01",
			total=1000,
			total_base_currency=1000,
			status="sent",
		)
		Bill.objects.create(
			organization=self.organization,
			party=vendor,
			number="BILL-MCP-001",
			date="2026-10-02",
			total=500,
			total_base_currency=500,
			status="received",
		)
		self.client_application = Application.objects.create(
			user=self.user,
			name="MCP test client",
			client_type="public",
			authorization_grant_type="authorization-code",
			redirect_uris="https://client.example/callback",
		)
		AccessToken.objects.create(
			user=self.user,
			application=self.client_application,
			token="mcp-test-token",
			expires=timezone.now() + timedelta(minutes=5),
			scope=f"acct:read org:{self.organization.pk}",
			resource=[settings.MCP_RESOURCE_URI],
		)
		self.headers = {
			"Authorization": "Bearer mcp-test-token",
			"Accept": "application/json, text/event-stream",
		}

	def _post_mcp(self, body, *, protocol_version=None, path="/mcp"):
		headers = dict(self.headers)
		headers["Content-Type"] = "application/json"
		if protocol_version:
			headers["MCP-Protocol-Version"] = protocol_version
		return self.http.post(path, headers=headers, content=json.dumps(body))

	def test_streamable_http_initialize_list_and_call(self):
		response = self._post_mcp({
			"jsonrpc": "2.0",
			"id": 1,
			"method": "initialize",
			"params": {
				"protocolVersion": "2026-07-28",
				"capabilities": {},
				"clientInfo": {"name": "test-client", "version": "1.0"},
			},
		}, path="/mcp/")
		self.assertEqual(response.status_code, 200, response.text)
		protocol_version = response.json()["result"]["protocolVersion"]
		self.assertTrue(protocol_version)

		response = self._post_mcp(
			{"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
			protocol_version=protocol_version,
		)
		self.assertEqual(response.status_code, 200, response.text)
		tools = {tool["name"] for tool in response.json()["result"]["tools"]}
		self.assertIn("whoami", tools)
		self.assertIn("search_accounts", tools)
		self.assertIn("list_invoices", tools)
		self.assertIn("list_bills", tools)
		self.assertIn("list_journals", tools)
		self.assertIn("list_inventory", tools)
		self.assertIn("get_profit_loss", tools)
		self.assertIn("get_balance_sheet", tools)
		self.assertIn("list_audit_logs", tools)
		self.assertIn("create_journal_draft", tools)

		response = self._post_mcp({
			"jsonrpc": "2.0",
			"id": 3,
			"method": "tools/call",
			"params": {
				"name": "create_journal_draft",
				"arguments": {"period_id": 1, "number": "J-TEST", "date": "2026-01-01"},
			},
		}, protocol_version=protocol_version)
		self.assertEqual(response.status_code, 200, response.text)
		self.assertTrue(response.json()["result"].get("isError", False))

		response = self._post_mcp({
			"jsonrpc": "2.0",
			"id": 4,
			"method": "tools/call",
			"params": {"name": "search_accounts", "arguments": {"q": "Cash"}},
		}, protocol_version=protocol_version)
		self.assertEqual(response.status_code, 200, response.text)
		result = response.json()["result"]
		self.assertFalse(result.get("isError", False))
		self.assertEqual(result["structuredContent"]["accounts"][0]["code"], "1000")

		response = self._post_mcp({
			"jsonrpc": "2.0",
			"id": 5,
			"method": "tools/call",
			"params": {"name": "list_invoices", "arguments": {}},
		}, protocol_version=protocol_version)
		self.assertEqual(response.status_code, 200, response.text)
		self.assertFalse(response.json()["result"].get("isError", False))
		self.assertEqual(response.json()["result"]["structuredContent"]["invoices"][0]["number"], "INV-MCP-001")

		response = self._post_mcp({
			"jsonrpc": "2.0",
			"id": 6,
			"method": "tools/call",
			"params": {"name": "list_bills", "arguments": {}},
		}, protocol_version=protocol_version)
		self.assertEqual(response.status_code, 200, response.text)
		self.assertFalse(response.json()["result"].get("isError", False))
		self.assertEqual(response.json()["result"]["structuredContent"]["bills"][0]["number"], "BILL-MCP-001")

	def test_invalid_resource_audience_is_rejected(self):
		token = AccessToken.objects.get(token="mcp-test-token")
		token.resource = ["https://wrong.example/mcp"]
		token.save(update_fields=["resource"])
		response = self.http.post(
			"/mcp",
			headers=self.headers,
			json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
				"protocolVersion": "2026-07-28",
				"capabilities": {},
				"clientInfo": {"name": "test-client", "version": "1.0"},
			}},
		)
		self.assertEqual(response.status_code, 401)

	def test_oauth_discovery_and_resource_metadata(self):
		oauth = Client().get("/.well-known/oauth-authorization-server")
		self.assertEqual(oauth.status_code, 200)
		oauth_data = oauth.json()
		self.assertEqual(oauth_data["issuer"], settings.SITE_URL)
		self.assertEqual(oauth_data["response_types_supported"], ["code"])
		self.assertEqual(oauth_data["grant_types_supported"], ["authorization_code", "refresh_token"])
		self.assertIn("none", oauth_data["token_endpoint_auth_methods_supported"])
		self.assertEqual(oauth_data["code_challenge_methods_supported"], ["S256"])
		self.assertTrue(oauth_data["authorization_endpoint"].endswith("/o/authorize/"))
		self.assertTrue(oauth_data["token_endpoint"].endswith("/o/token/"))
		self.assertTrue(oauth_data["registration_endpoint"].endswith("/o/register/"))
		openid = Client().get("/.well-known/openid-configuration")
		self.assertEqual(openid.status_code, 200)
		self.assertEqual(openid.json()["issuer"], settings.SITE_URL)

		resource = self.http.get("/.well-known/oauth-protected-resource/mcp")
		self.assertEqual(resource.status_code, 200)
		self.assertEqual(resource.json()["resource"], settings.MCP_RESOURCE_URI)
		self.assertEqual(resource.json()["authorization_servers"], [settings.SITE_URL])

	def test_dynamic_client_registration_creates_public_pkce_client(self):
		response = Client().post(
			"/o/register/",
			data=json.dumps({
				"client_name": "ChatGPT MCP test",
				"redirect_uris": ["https://client.example/callback"],
				"grant_types": ["authorization_code", "refresh_token"],
				"response_types": ["code"],
				"token_endpoint_auth_method": "none",
				"scope": "acct:read acct:draft",
			}),
			content_type="application/json",
		)
		self.assertEqual(response.status_code, 201, response.content)
		application = Application.objects.get(client_id=response.json()["client_id"])
		self.assertEqual(application.client_type, "public")
		self.assertEqual(application.authorization_grant_type, "authorization-code")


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
			"scope": "acct:read org:999",
			"allow": True,
		})

		view.form_valid(form)

		self.assertEqual(
			view.create_authorization_response.call_args.kwargs["scopes"],
			f"acct:read org:{organization.pk}",
		)

	def test_oauth_code_exchange_preserves_org_scope_and_resource(self):
		user = User.objects.create_user(username="flow-user", email="flow@example.com", password="ValidPassword123!")
		organization = Organization.objects.create(name="Flow Org", slug="flow-org")
		Membership.objects.create(user=user, organization=organization, role_name="owner")
		redirect_uri = "https://client.example/callback"
		application = Application.objects.create(
			user=user,
			name="OAuth flow client",
			client_type="public",
			authorization_grant_type="authorization-code",
			redirect_uris=redirect_uri,
		)
		verifier = "a" * 43
		challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
		client = Client()
		client.force_login(user)
		session = client.session
		session["org_id"] = organization.pk
		session.save()
		authorization = {
			"response_type": "code",
			"client_id": application.client_id,
			"redirect_uri": redirect_uri,
			"scope": "acct:read",
			"state": "state-value",
			"code_challenge": challenge,
			"code_challenge_method": "S256",
			"resource": settings.MCP_RESOURCE_URI,
		}

		consent_page = client.get("/o/authorize/", authorization)
		self.assertEqual(consent_page.status_code, 200, consent_page.content)
		consent = client.post(
			"/o/authorize/",
			{**authorization, "allow": "on"},
			headers={"origin": "http://localhost:8000"},
		)
		self.assertEqual(consent.status_code, 302, consent.content)
		self.assertIn("code=", consent["Location"], consent["Location"])
		grant = Grant.objects.get(user=user, application=application)
		self.assertIn(f"org:{organization.pk}", grant.scope.split())
		self.assertEqual(grant.resource, [settings.MCP_RESOURCE_URI])

		token_response = client.post("/o/token/", {
			"grant_type": "authorization_code",
			"code": consent["Location"].split("code=", 1)[1].split("&", 1)[0],
			"redirect_uri": redirect_uri,
			"client_id": application.client_id,
			"code_verifier": verifier,
		})
		self.assertEqual(token_response.status_code, 200, token_response.content)
		access_token = AccessToken.objects.get(token=token_response.json()["access_token"])
		self.assertIn(f"org:{organization.pk}", access_token.scope.split())
		self.assertEqual(access_token.resource, [settings.MCP_RESOURCE_URI])
