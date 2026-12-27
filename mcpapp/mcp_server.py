import json
from datetime import timezone as datetime_timezone
from types import SimpleNamespace
from typing import Any
from urllib.parse import urlsplit

from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken as MCPAccessToken
from mcp.server.auth.provider import TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings

from accounts.models import Membership
from oauth2_provider.models import AccessToken as DjangoAccessToken
from .server import (
    create_journal_draft as create_journal_draft_view,
    get_trial_balance as get_trial_balance_view,
    list_permissions as list_permissions_view,
    post_document as post_document_view,
    search_accounts as search_accounts_view,
    list_invoices as list_invoices_view,
    list_bills as list_bills_view,
    list_journals as list_journals_view,
    list_inventory as list_inventory_view,
    get_profit_loss as get_profit_loss_view,
    get_balance_sheet as get_balance_sheet_view,
    list_audit_logs as list_audit_logs_view,
    whoami as whoami_view,
)


TOOL_SCOPES = {
    "whoami": "acct:read",
    "list_permissions": "acct:read",
    "get_trial_balance": "acct:read",
    "create_journal_draft": "acct:draft",
    "post_document": "acct:post",
    "search_accounts": "acct:read",
    "list_invoices": "acct:read",
    "list_bills": "acct:read",
    "list_journals": "acct:read",
    "list_inventory": "acct:read",
    "get_profit_loss": "acct:read",
    "get_balance_sheet": "acct:read",
    "list_audit_logs": "acct:read",
}


def _verified_token(raw_token: str) -> MCPAccessToken | None:
    try:
        token = DjangoAccessToken.objects.select_related("user", "application").get(
            token=raw_token,
            expires__gt=timezone.now(),
        )
    except DjangoAccessToken.DoesNotExist:
        return None

    resources = token.resource if isinstance(token.resource, list) else []
    if not token.user_id or settings.MCP_RESOURCE_URI not in resources:
        return None

    org_ids = [scope[4:] for scope in token.scope.split() if scope.startswith("org:")]
    if len(org_ids) != 1 or not org_ids[0].isdigit():
        return None
    organization_id = int(org_ids[0])
    if not Membership.objects.filter(user_id=token.user_id, organization_id=organization_id).exists():
        return None

    return MCPAccessToken(
        token=raw_token,
        client_id=token.application.client_id if token.application_id else "",
        scopes=[scope for scope in token.scope.split() if not scope.startswith("org:")],
        expires_at=int(token.expires.astimezone(datetime_timezone.utc).timestamp()),
        resource=settings.MCP_RESOURCE_URI,
        subject=str(token.user_id),
        claims={"org_id": organization_id},
    )


class DjangoTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> MCPAccessToken | None:
        return await sync_to_async(_verified_token, thread_sensitive=True)(token)


def _call_legacy_tool(name: str, arguments: dict[str, Any], user_id: str, organization_id: int) -> dict[str, Any]:
    user = get_user_model().objects.filter(pk=user_id).first()
    if user is None or not Membership.objects.filter(user=user, organization_id=organization_id).exists():
        raise ToolError("The token's user is no longer a member of this organization.")

    read_only = name in {
        "whoami", "list_permissions", "get_trial_balance", "search_accounts",
        "list_invoices", "list_bills", "list_journals", "list_inventory",
        "get_profit_loss", "get_balance_sheet", "list_audit_logs",
    }
    request = SimpleNamespace(
        method="GET" if read_only else "POST",
        path="/mcp",
        session={"org_id": organization_id},
        user=user,
    )
    if read_only:
        request.GET = arguments
    else:
        request.body = json.dumps(arguments).encode()

    handlers = {
        "whoami": whoami_view,
        "list_permissions": list_permissions_view,
        "get_trial_balance": get_trial_balance_view,
        "create_journal_draft": create_journal_draft_view,
        "post_document": post_document_view,
        "search_accounts": search_accounts_view,
        "list_invoices": list_invoices_view,
        "list_bills": list_bills_view,
        "list_journals": list_journals_view,
        "list_inventory": list_inventory_view,
        "get_profit_loss": get_profit_loss_view,
        "get_balance_sheet": get_balance_sheet_view,
        "list_audit_logs": list_audit_logs_view,
    }
    response = handlers[name](request)
    result = json.loads(response.content)
    if response.status_code >= 400:
        raise ToolError(result.get("message") or result.get("error") or "The requested action was denied.")
    return result


async def _invoke(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    token = get_access_token()
    if token is None:
        raise ToolError("Authentication required.")
    required_scope = TOOL_SCOPES[name]
    if required_scope not in token.scopes:
        raise ToolError(f"The {required_scope} scope is required.")
    organization_id = (token.claims or {}).get("org_id")
    if not organization_id:
        raise ToolError("The access token is not bound to an organization.")
    return await sync_to_async(_call_legacy_tool, thread_sensitive=True)(
        name,
        arguments or {},
        token.subject or "",
        int(organization_id),
    )


mcp_server = MCPServer(
    name="LedgerMCP",
    title="LedgerMCP Accounting",
    description="Organization-scoped accounting tools for LedgerMCP.",
    version="1.0.0",
    auth=AuthSettings(
        issuer_url=settings.SITE_URL,
        resource_server_url=settings.MCP_RESOURCE_URI,
        required_scopes=[],
        scopes_supported=["acct:read", "acct:draft", "acct:post", "acct:admin"],
        validate_token_resource=True,
    ),
    token_verifier=DjangoTokenVerifier(),
    log_level=None,
)


@mcp_server.tool(name="whoami", description="Show the authenticated user and selected organization.", structured_output=True)
async def whoami() -> dict[str, Any]:
    return await _invoke("whoami")


@mcp_server.tool(name="list_permissions", description="List effective permissions in the selected organization.", structured_output=True)
async def list_permissions() -> dict[str, Any]:
    return await _invoke("list_permissions")


@mcp_server.tool(name="get_trial_balance", description="Get the organization's general-ledger trial balance.", structured_output=True)
async def get_trial_balance(to_date: str | None = None) -> dict[str, Any]:
    return await _invoke("get_trial_balance", {"to_date": to_date} if to_date else {})


@mcp_server.tool(name="create_journal_draft", description="Create a draft journal entry. This does not post it.", structured_output=True)
async def create_journal_draft(
    period_id: int,
    number: str,
    date: str,
    narration: str = "",
    lines: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    return await _invoke("create_journal_draft", {
        "period_id": period_id,
        "number": number,
        "date": date,
        "narration": narration,
        "lines": lines or [],
    })


@mcp_server.tool(name="post_document", description="Post a draft journal entry by ID.", structured_output=True)
async def post_document(id: int) -> dict[str, Any]:
    return await _invoke("post_document", {"id": id})


@mcp_server.tool(name="search_accounts", description="Search active organization accounts by code or name.", structured_output=True)
async def search_accounts(q: str = "") -> dict[str, Any]:
    return await _invoke("search_accounts", {"q": q})


@mcp_server.tool(name="list_invoices", description="List organization sales invoices, optionally filtered by status.", structured_output=True)
async def list_invoices(status: str | None = None) -> dict[str, Any]:
    return await _invoke("list_invoices", {"status": status} if status else {})


@mcp_server.tool(name="list_bills", description="List organization purchase bills, optionally filtered by status.", structured_output=True)
async def list_bills(status: str | None = None) -> dict[str, Any]:
    return await _invoke("list_bills", {"status": status} if status else {})


@mcp_server.tool(name="list_journals", description="List organization journal entries.", structured_output=True)
async def list_journals() -> dict[str, Any]:
    return await _invoke("list_journals")


@mcp_server.tool(name="list_inventory", description="List inventory products and recent stock moves.", structured_output=True)
async def list_inventory() -> dict[str, Any]:
    return await _invoke("list_inventory")


@mcp_server.tool(name="get_profit_loss", description="Get profit and loss totals for a date range.", structured_output=True)
async def get_profit_loss(from_date: str, to_date: str) -> dict[str, Any]:
    return await _invoke("get_profit_loss", {"from_date": from_date, "to_date": to_date})


@mcp_server.tool(name="get_balance_sheet", description="Get balance sheet totals as of a date.", structured_output=True)
async def get_balance_sheet(to_date: str | None = None) -> dict[str, Any]:
    return await _invoke("get_balance_sheet", {"to_date": to_date} if to_date else {})


@mcp_server.tool(name="list_audit_logs", description="List recent organization audit records.", structured_output=True)
async def list_audit_logs() -> dict[str, Any]:
    return await _invoke("list_audit_logs")


application = mcp_server.streamable_http_app(
    streamable_http_path="/mcp",
    json_response=True,
    stateless_http=True,
    host="0.0.0.0",
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            urlsplit(settings.SITE_URL).netloc,
            "localhost:8000",
            "127.0.0.1:8000",
        ],
        allowed_origins=[
            settings.SITE_URL,
            "http://localhost:8000",
            "http://127.0.0.1:8000",
            "https://chatgpt.com",
            "https://chat.openai.com",
        ],
    ),
)