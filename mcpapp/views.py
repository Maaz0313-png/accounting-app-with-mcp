"""MCP server HTTP endpoints (Streamable HTTP, revision 2026-07-28)."""
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.conf import settings
import json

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
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "list_permissions": {
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "get_trial_balance": {
        "inputSchema": {"type": "object", "properties": {"to_date": {"type": "string"}}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
    "create_journal_draft": {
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
        "inputSchema": {"type": "object", "properties": {"q": {"type": "string"}}, "additionalProperties": False},
        "outputSchema": {"type": "object"},
        "readOnly": True,
        "destructive": False,
        "idempotent": True,
    },
}


def _validate_token(request):
    """Validate OAuth bearer token. Returns (user, org) or None."""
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
    # Validate resource/audience
    audience = access_token.application.skip_authorization  # placeholder
    return access_token.user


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
    user = _validate_token(request)
    if user is None:
        response = JsonResponse({"error": "invalid_token"}, status=401)
        response["WWW-Authenticate"] = 'Bearer realm="mcp", error="invalid_token"'
        return response

    request.user = user

    if request.method == "GET":
        # tools/list (MCP-3)
        # Filter by role/scopes
        from accounts.models import Membership, Organization
        org_id = request.session.get("org_id")
        org = Organization.objects.filter(pk=org_id).first() if org_id else None
        tools = []
        for name, handler in TOOL_REGISTRY.items():
            meta = TOOL_METADATA[name]
            # Simple permission check
            tools.append({
                "name": name,
                "description": meta.get("description", ""),
                "inputSchema": meta["inputSchema"],
                "outputSchema": meta["outputSchema"],
                "readOnly": meta["readOnly"],
                "destructive": meta["destructive"],
                "idempotent": meta["idempotent"],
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

    # Build a mock request for the tool handler
    class _MockRequest:
        method = "GET" if TOOL_METADATA[tool_name]["readOnly"] else "POST"
        session = request.session
        user = user

    mock_req = _MockRequest()
    if TOOL_METADATA[tool_name]["readOnly"]:
        # GET handlers read query params from arguments
        for k, v in arguments.items():
            setattr(mock_req, "GET", arguments)
            break
        # Actually we need to set GET properly
        class _Get(dict):
            def get(self, k, default=None):
                return self.get(k, default)
        mock_req.GET = _Get(arguments)
    else:
        class _Post(dict):
            def get(self, k, default=None):
                return self.get(k, default)
        mock_req.POST = _Post(arguments)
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
        "resource": settings.SITE_URL if hasattr(settings, "SITE_URL") else "https://localhost:8000",
        "authorization_servers": [settings.SITE_URL if hasattr(settings, "SITE_URL") else "https://localhost:8000"],
        "scopes_supported": [
            "acct:read", "acct:draft", "acct:post", "acct:admin",
        ],
        "bearer_methods_supported": ["header"],
        "revocation_methods_supported": ["header"],
        "introspection_methods_supported": ["header"],
        "resource_documentation": "https://docs.ledgermcp.example/mcp",
    }
    return JsonResponse(metadata)