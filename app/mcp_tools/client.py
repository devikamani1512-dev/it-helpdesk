import asyncio
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

params = StdioServerParameters(command=sys.executable, args=["-m", "app.mcp_tools.server"])

async def _call(name, args):
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, args)
            return result.content[0].text

def call_tool(name: str, args: dict) -> str:
    return asyncio.run(_call(name, args))

if __name__ == "__main__":
    print(call_tool("check_server_status", {"service": "vpn"}))
    print(call_tool("create_ticket", {"title": "VPN down", "category": "Network", "severity": "High"}))