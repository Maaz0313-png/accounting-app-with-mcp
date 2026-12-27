"""
ASGI config for ledgermcp project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ledgermcp.settings')

django_application = get_asgi_application()

from mcpapp.mcp_server import application as mcp_application


async def application(scope, receive, send):
    path = scope.get("path", "")
    if scope["type"] == "lifespan":
        await mcp_application(scope, receive, send)
    elif path in {"/mcp", "/mcp/"}:
        if path == "/mcp/":
            scope = {**scope, "path": "/mcp", "raw_path": b"/mcp"}
        await mcp_application(scope, receive, send)
    elif path == "/.well-known/oauth-protected-resource/mcp":
        await mcp_application(scope, receive, send)
    else:
        await django_application(scope, receive, send)
