"""MCP server HTTP endpoints (Streamable HTTP, revision 2026-07-28)."""
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
import json
from types import SimpleNamespace

from .server import whoami, list_permissions, get_trial_balance, create_journal_draft, post_document, search_accounts


TOOL_REGISTRY = {
    "whoami": whoami,
    "list_permissions": list_permissions,
    "get_trial_balance": get_trial_balance,
    "create_journal_draft": create_journal_draft,
    "post_document": post_document,
    "search_accounts": search_accounts,
}

TOOL_METADATA = {
    "whoami": {
        "scope": "acct:read",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "list_permissions": {
        "scope": "acct:read",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "get_trial_balance": {
        "scope": "acct:read",
        "inputSchema": {"type": "object", "properties": {"to_date": {"type": "string"}}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "create_journal_draft": {
        "scope": "acct:draft",
        "inputSchema": {
            "type": "object",
            "properties": {
                "period_id": {"type": "integer"},
                "number": {"type": "string"},
                "date": {"type": "string"},
                "narration": {"type": "string"},
                "lines": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "account_id": {"type": "integer"},
                            "debit": {"type": "number"},
                            "credit": {"type": "number"},
                            "description": {"type": "string"},
                        },
                        "required": ["account_id"],
                    },
                },
            },
            "required": ["period_id", "number", "date"],
            "additionalProperties": False,
        },
        "outputSchema": {"type": "object"},
        "readOnly": False,
        "destructive": False,
        "idempotent": False,
    },
    "post_document": {
        "scope": "acct:post",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "integer"}},
            "required": ["id"],
            "additionalProperties": False,
        },
        "outputSchema": {"type": "object"},
        "readOnly": False,
        "destructive": True,
        "idempotent": False,
    },
    "search_accounts": {
        "scope": "acct:read",
        "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
}


def _validate_token(request):
    """Return a valid MCP access token or None."""
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    token = auth[7:]
    from oauth2_provider.models import AccessToken
    from django.utils import timezone
    try:
        access_token = AccessToken.objects.select_related("user", "application").get(
            token=token, expires__gt=timezone.now()
        )
    except AccessToken.DoesNotExist:
        return None
    if not access_token.user or settings.MCP_RESOURCE_URI not in access_token.resource:
        return None
    return access_token


def _organization_for_token(access_token):
    from accounts.models import Membership, Organization

    org_scopes = [scope[4:] for scope in access_token.scope.split() if scope.startswith("org:")]
    if len(org_scopes) != 1 or not org_scopes[0].isdigit():
        return None
    return Organization.objects.filter(
        pk=org_scopes[0],
        memberships__user=access_token.user,
    ).first()


@csrf_exempt
@require_http_methods(["GET", "POST"])
def mcp_endpoint(request):
    """Single Streamable HTTP MCP endpoint."""
    # Origin validation (MCP-2)
    origin = request.headers.get("Origin", "")
    allowed_origin = getattr(settings, "MCP_ALLOWED_ORIGIN", "*")
    if allowed_origin != "*" and origin != allowed_origin:
        return JsonResponse({"error": "invalid_origin"}, status=403)

    # MCP protocol version check (MCP-2)
    mcp_version = request.headers.get("Mcp-Protocol-Version", "")
    if mcp_version and mcp_version != "2026-07-28":
        return JsonResponse({"error": "unsupported_protocol_version"}, status=400)

    # Auth
    access_token = _validate_token(request)
    if access_token is None:
        response = JsonResponse({"error": "invalid_token"}, status=401)
        response["WWW-Authenticate"] = 'Bearer realm="mcp", error="invalid_token"'
        return response

    user = access_token.user
    org = _organization_for_token(access_token)
    if org is None:
        return JsonResponse({"error": "organization_not_bound"}, status=403)

    request.user = user
    token_scopes = set(access_token.scope.split())

    if request.method == "GET":
        # tools/list (MCP-3)
        tools = []
        for name, handler in TOOL_REGISTRY.items():
            meta = TOOL_METADATA[name]
            if meta["scope"] not in token_scopes:
                continue
            tools.append({
                "name": name,
                "description": meta.get("description", ""),
                "inputSchema": meta["inputSchema"],
                "outputSchema": meta["outputSchema"],
                "readOnly": meta["readOnly"],
                "destructive": meta["destructive"],
                "idempotent": meta["idempotent"],
                "scope": meta["scope"],
            })
        # Fixed order
        tools.sort(key=lambda t: t["name"])
        return JsonResponse({"tools": tools})

    # POST - tools/call
    try:
        body = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"jsonrpc": "2.0", "error": {"code": -32700, "message": "Parse error"}}, status=400)

    method = body.get("method", "")
    params = body.get("params", {}) or {}
    tool_name = params.get("name", "")
    arguments = params.get("arguments", {}) or {}

    if method != "tools/call":
        return JsonResponse({"jsonrpc": "2.0", "error": {"code": -32601, "message": "Method not found"}}, status=400)

    if tool_name not in TOOL_REGISTRY:
        return JsonResponse({"jsonrpc": "2.0", "error": {"code": -32602, "message": "Invalid tool"}}, status=400)

    required_scope = TOOL_METADATA[tool_name]["scope"]
    if required_scope not in token_scopes:
        return JsonResponse(
            {"jsonrpc": "2.0", "error": {"code": -32003, "message": "insufficient_scope"}},
            status=403,
        )

    # Build a request-like object for the existing tool handlers.
    read_only = TOOL_METADATA[tool_name]["readOnly"]
    mock_req = SimpleNamespace(
        method="GET" if read_only else "POST",
        session={"org_id": org.pk},
        user=user,
    )
    if read_only:
        mock_req.GET = arguments
    else:
        mock_req.body = json.dumps(arguments).encode()

    try:
        result = TOOL_REGISTRY[tool_name](mock_req)
        # Extract JSON content from JsonResponse
        content = json.loads(result.content)
        return JsonResponse({
            "jsonrpc": "2.0",
            "result": {"structuredContent": content},
        })
    except Exception as exc:  # noqa: BLE001
        return JsonResponse({
            "jsonrpc": "2.0",
            "error": {"code": -32603, "message": str(exc)},
        }, status=500)


@require_http_methods(["GET"])
def protected_resource_metadata(request):
    """RFC 9728 Protected Resource Metadata."""
    metadata = {
        "resource": settings.MCP_RESOURCE_URI,
        "authorization_servers": [settings.SITE_URL],
        "scopes_supported": [
            "acct:read", "acct:draft", "acct:post", "acct:admin",
        ],
        "bearer_methods_supported": ["header"],
        "revocation_methods_supported": ["header"],
        "introspection_methods_supported": ["header"],
        "resource_documentation": "https://docs.ledgermcp.example/mcp",
    }
    return JsonResponse(metadata)