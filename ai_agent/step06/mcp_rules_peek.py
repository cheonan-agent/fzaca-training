# step06/mcp_rules_peek.py — 6장: 우리가 만든 MCP 서버에 클라이언트로 붙어 본다 (get_article은 LLM을 부르지 않는다)
import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient

SERVERS = {
    "alab": {"url": "http://127.0.0.1:8001/mcp", "transport": "streamable_http"},
}


async def main() -> None:
    client = MultiServerMCPClient(SERVERS)
    tools = await client.get_tools()  # 서버를 띄우고 → 도구 목록을 묻고 → LangChain 도구로 바꾼다 (STEP 05 6장과 같다)
    for t in tools:
        print(f"{t.name:<12} 인자: {list(t.args)}")
        print(f"{'':<12} 설명: {t.description.splitlines()[0][:60]}")
    article = next(t for t in tools if t.name == "get_article")
    result = await article.ainvoke({"article": "제26조"})
    print("\nget_article('제26조') →", result[0]["text"][:80])
    search = next(t for t in tools if t.name == "search_rules")
    found = await search.ainvoke({"query": "연차 이월"})
    print("search_rules('연차 이월') →", found[0]["text"].splitlines()[0][:60])
    resources = await client.get_resources("alab", uris=["rules://articles"])  # 리소스: 읽기용 자료
    print("\nrules://articles 앞 3줄:\n" + "\n".join(resources[0].as_string().splitlines()[:3]))
    prompt = await client.get_prompt("alab", "rule_question", arguments={"topic": "연차 이월"})  # arguments=는 이름을 써서 넘긴다
    print("\nrule_question →", prompt[0].content)


asyncio.run(main())