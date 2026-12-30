# app/mcp_server.py — 우리 사내 규정 검색을 MCP 서버로 내놓는다 (STEP 06 6장)
# 실행: uv run python -m app.mcp_server          (stdio — 클라이언트가 이 프로그램을 띄운다)
#       uv run python -m app.mcp_server --http   (HTTP — http://127.0.0.1:8001/mcp 에서 기다린다)
import logging
import sys
from functools import lru_cache

from mcp.server.fastmcp import FastMCP

from app.agent.tools import search_rules as _search_rules
from app.config import RULES_PATH
from app.rag.loader import load_document
from app.rag.splitter import split_by_article

logging.basicConfig(level=logging.INFO, stream=sys.stderr)  # stdio 서버는 stdout으로 메시지를 주고받는다 → 로그는 stderr로
mcp = FastMCP("alab-rules", host="127.0.0.1", port=8001)


@lru_cache
def articles() -> dict:
    """조항 번호 → 조항 청크 (규정 파일을 한 번만 읽는다)"""
    return {c.metadata["article"]: c for c in split_by_article(load_document(RULES_PATH))}


@mcp.tool()
async def search_rules(query: str) -> str:
    """에이랩 사내 규정(취업규칙)에서 질문과 관련된 조항을 찾아 원문을 돌려준다.
    연차 · 휴가 · 근무시간 · 출장 · 보안 · 교육 · 복리후생 같은 회사 제도를 확인할 때 쓴다.
    query에는 규정 용어를 쓴 짧은 검색 문장을 넣는다(예: '조부모 사망 경조 휴가')."""
    return await _search_rules.ainvoke({"query": query})  # 챗봇의 도구를 그대로 쓴다 (.env 검색 설정을 따른다)


@mcp.tool()
def get_article(article: str) -> str:
    """조항 번호(예: '제26조')로 그 조항의 원문 전체를 돌려준다. 번호를 이미 알 때 쓴다. 검색하지 않는다."""
    chunk = articles().get(article.strip())
    return chunk.page_content if chunk else f"{article}는 없는 조항이다. 조항 번호는 '제26조'처럼 쓴다"


@mcp.resource("rules://articles")
def article_list() -> str:
    """사내 규정의 조항 번호와 제목 목록"""
    return "\n".join(f"{num} ({c.metadata['title']})" for num, c in articles().items())


# 확장 — app/mcp_server.py (article_list 아래에 추가)
@mcp.prompt()
def rule_question(topic: str) -> str:
    """사내 규정 질문 틀"""
    return f"에이랩 사내 규정에서 '{topic}'에 관한 조항을 search_rules로 찾고, 조항 번호와 함께 3문장 이내로 설명해 줘."


if __name__ == "__main__":
    mcp.run(transport="streamable-http" if "--http" in sys.argv else "stdio")