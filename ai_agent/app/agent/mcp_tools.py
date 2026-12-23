# app/agent/mcp_tools.py — MCP 서버의 도구를 LangChain 도구로 가져온다 (STEP 05 6장)
import logging

from langchain_core.tools import BaseTool
from langchain_mcp_adapters.client import MultiServerMCPClient

from app.config import MCP_ENABLED

logger = logging.getLogger(__name__)

# 연결할 MCP 서버 목록. stdio: 서버를 내 PC의 프로그램으로 띄우고 표준 입출력으로 주고받는다.
MCP_SERVERS = {
    "time": {
        "command": "uvx",
        "args": ["mcp-server-time", "--local-timezone=Asia/Seoul"],
        "transport": "stdio",
    },
}

_tools: list[BaseTool] | None = None  # 한 번 가져오면 다시 쓴다


async def get_mcp_tools() -> list[BaseTool]:
    """MCP_ENABLED=true면 MCP 서버의 도구 목록을 가져온다. 실패하면 MCP 도구 없이 돈다."""
    global _tools
    if not MCP_ENABLED:
        return []
    if _tools is None:
        try:
            _tools = await MultiServerMCPClient(MCP_SERVERS).get_tools()
            logger.info("MCP 도구 %d개: %s", len(_tools), [t.name for t in _tools])
        except Exception:  # 서버를 못 띄워도 챗봇은 멈추지 않는다
            logger.exception("MCP 서버에 연결하지 못했다 — MCP 도구 없이 진행한다")
            return []
    return _tools