# step04/condense_demo.py — 5장: 앞 대화를 보고 독립 질문으로 바꾸기 (LLM 호출 비용이 든다)
import asyncio

from app.rag.chain import build_retriever
from app.rag.rewrite import condense_question

history = [
    {"role": "user", "content": "연차는 며칠 전에 신청해야 해?"},
    {"role": "assistant", "content": "연차는 사용 예정일 3일 전까지 전자결재 시스템으로 소속 부서장의 승인을 받아야 합니다. (제26조)"},
]
followups = ["그럼 반차는?", "급하게 아프면?", "출장 보고서는 언제 내?"]
search = build_retriever(k=4, search="vector")


async def main() -> None:
    for q in followups:
        standalone = await condense_question(history, q)
        before = [d.metadata["article"] for d in await search.ainvoke(q)]
        after = [d.metadata["article"] for d in await search.ainvoke(standalone)]
        print(f"\n새 질문  : {q}\n독립 질문: {standalone}\n  그대로 검색 : {before}\n  바꿔서 검색 : {after}")


asyncio.run(main())