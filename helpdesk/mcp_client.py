"""Real MCP client over stdio; no direct SQL from the agent."""
import json
import sys
from datetime import timedelta
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from .config import ROOT, DATABASE_URL, EMPLOYEE_ID

async def call_tool(name: str, args: dict) -> dict:
    if name not in {"get_leave_balance","create_ticket"}:
        raise ValueError("Unexpected tool")
    params = StdioServerParameters(command=sys.executable, args=["-m","helpdesk.mcp_server"],
                                   cwd=ROOT, env={"DATABASE_URL":DATABASE_URL,"DEMO_EMPLOYEE_ID":EMPLOYEE_ID})
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, args, read_timeout_seconds=timedelta(seconds=8))
            if result.isError:
                raise RuntimeError("MCP tool returned an error")
            if result.structuredContent is not None:
                return result.structuredContent
            for block in result.content:
                if block.type == "text":
                    return json.loads(block.text)
            raise RuntimeError("MCP tool returned no data")
