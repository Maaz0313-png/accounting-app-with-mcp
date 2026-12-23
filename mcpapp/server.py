from mcp.server.mcpserver import MCPServer

mcp = MCPServer("LedgerMCP")


@mcp.tool()
def whoami() -> str:
    """Return the authenticated user context."""
    return "ledgermcp"


@mcp.tool()
def list_permissions() -> list[str]:
    """List permissions for the current token."""
    return []
