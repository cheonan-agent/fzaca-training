# 도전 — step05/mcp_fail_check.py : MCP 서버를 못 띄워도 멈추지 않는지 확인
import asyncio
from app.agent import mcp_tools
mcp_tools.MCP_ENABLED = True
mcp_tools.MCP_SERVERS["time"]["command"] = "uvx-wrong"
print(asyncio.run(mcp_tools.get_mcp_tools()))