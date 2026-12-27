"""OAuth protected-resource metadata endpoint."""
from django.http import JsonResponse
from django.conf import settings
from django.views.decorators.http import require_http_methods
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
        "resource_documentation": settings.SITE_URL,
    }
    return JsonResponse(metadata)