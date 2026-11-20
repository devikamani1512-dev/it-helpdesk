import random
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("helpdesk-tools")

@mcp.tool()
def check_server_status(service: str) -> str:
    """Check whether a service (vpn, email, wifi) is up or down."""
    mock = {"vpn": "DOWN"}
    return f"{service}: {mock.get(service.lower(), 'UP')}"

@mcp.tool()
def create_ticket(title: str, category: str, severity: str) -> str:
    """Create a support ticket and return its ID."""
    return f"TICKET-{random.randint(1000, 9999)}"

@mcp.tool()
def reset_password(username: str) -> str:
    """RISKY: reset a user's password and send a reset link."""
    return f"Password reset link sent for {username}"

if __name__ == "__main__":
    mcp.run()