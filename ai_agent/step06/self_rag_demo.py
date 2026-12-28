# step06/self_rag_demo.py — 2장: 찾고 → 채점하고 → 부족하면 다시 찾는 그래프 (LLM 호출 비용이 든다)
import asyncio

from app.graph.self_rag import build_checked_retriever
from app.llm import generate_answer
from app.rag.chain import build_messages, build_retriever

QUESTIONS = ["감기로 이틀 쉬면 연차에서 빠져?", "회사 주차장은 몇 대까지 댈 수 있어?"]


async def main() -> None:
    # STEP 04 7장 도전과 같은 조건: 벡터 검색만 (질문 다시 쓰기는 그래프의 rewrite 노드가 맡는다)
    rag = build_checked_retriever(search=build_retriever(k=4, search="vector", rewrite="none"))
    for question in QUESTIONS:
        state = await rag.ainvoke({"question": question})
        print(f"\nQ. {question}")
        for i, query in enumerate(state["tried"], 1):
            print(f"  {i}번째 검색: {query}")
        kept = [d.metadata["article"] for d in state["kept"]]
        print(f"  검색 {state['attempts']}번 → 쓸모 있는 조항 {kept or '없음'}")
        if state["kept"]:
            answer, _ = await generate_answer(build_messages({"question": question, "docs": state["kept"]}))
            print(f"  답: {answer.answer} {answer.sources}")
        else:
            print("  답: 사내 규정에서 찾을 수 없습니다. 인사팀에 문의해 주세요.")


asyncio.run(main())