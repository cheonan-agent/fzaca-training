# step05/pattern_reflect.py — 7장: 성찰 — 쓰고, 검토하고, 고친다 (LLM 호출 비용이 든다)
import asyncio

from pydantic import BaseModel, Field

from app.agent.tools import search_rules
from app.llm import chat_model
from app.guards import count_sentences



class Review(BaseModel):
    problems: list[str] = Field(description="근거에 없는 내용, 빠진 수치·기한, 3문장 초과 같은 문제. 없으면 빈 목록")
    ok: bool = Field(description="고칠 것이 없으면 true")


reviewer = chat_model.with_structured_output(Review)
MAX_ROUNDS = 2  # 고치기는 두 번까지만 (멈추는 조건)


async def main() -> None:
    question = "출장 규정을 표로 정리해 줘"  # f05 — 스프린트 v0.4에서 길이 규칙에 걸린 문항
    context = await search_rules.ainvoke({"query": "출장비 정산 보고서"})
    rule = "아래 규정만 근거로 3문장 이내, 존댓말로 답한다. 표가 필요하면 3문장 안에서 요약한다."
    draft = (await chat_model.ainvoke([{"role": "system", "content": f"{rule}\n{context}"},
                                       {"role": "user", "content": question}])).text
    for round_ in range(1, MAX_ROUNDS + 1):
        if count_sentences(draft) > 3:  # 코드로 셈 수 있는 기준은 코드로 먼저
            review = Review(problems=["3문장을 넘었다. 표 대신 3문장 안에서 요약한다"], ok=False)
        else:
            review = await reviewer.ainvoke([
                {"role": "system", "content": f"답변을 검토한다. 기준: {rule}\n<근거>\n{context}\n</근거>"},
                {"role": "user", "content": f"<질문>{question}</질문>\n<답변>{draft}</답변>"},
            ])
            print(f"[{round_}차 검토] ok={review.ok} 문제={review.problems}")
            if review.ok:
                break
            draft = (await chat_model.ainvoke([
                {"role": "system", "content": f"{rule}\n{context}"},
                {"role": "user", "content": f"질문: {question}\n이전 답: {draft}\n고칠 점: {review.problems}\n고친 답만 쓴다."},
            ])).text
    print("최종 답:", draft)


asyncio.run(main())