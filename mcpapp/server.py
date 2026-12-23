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

@mcp.tool()
def get_trial_balance() -> dict:
    """Return trial balance (placeholder)."""
    return {"lines": []}

@mcp.tool()
def create_journal_draft(narration: str) -> dict:
    """Create a draft journal entry (placeholder)."""
    return {"id": None, "narration": narration, "status": "draft"}
