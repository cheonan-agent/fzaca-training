# step03/lcel_rag.py — 7장: app/rag/chain.py의 체인을 실행해 보기
import asyncio

from app.rag.chain import build_rag_chain

chain = build_rag_chain(k=4)

# 체인이 어떤 단계로 이루어졌는지 그림으로 보기 (uv add grandalf 필요)
chain.get_graph().print_ascii()

state = asyncio.run(chain.ainvoke({"question": "할머니가 돌아가시면 휴가 며칠이야?"}))
answer, usage = state["answer"]
print("결과 키:", list(state.keys()))
print("검색된 조항:", [d.metadata["article"] for d in state["docs"]])
print("답변:", answer.answer, answer.sources)