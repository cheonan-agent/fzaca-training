# step04/export_samples.py — 2장: RAGAS로 잴 표본 만들기 (챗봇 v0.3으로 답을 받는다, LLM 호출 비용이 든다)
import asyncio
import json
from pathlib import Path

from app.rag.chain import build_rag_chain
from evals.run_eval import load_dataset

# 문항별 모범 답안(reference) — 사람이 규정을 보고 쓴 정답이다
REFERENCES = {
    "d01": "연차는 사용 예정일 3일 전까지 전자결재로 소속 부서장의 승인을 받아야 한다.",
    "d04": "출장비는 출장 종료 후 7일 이내에 증빙 서류를 첨부해 정산 신청해야 한다.",
    "d05": "출장 보고서는 복귀 후 5영업일 이내에 전자결재로 제출해야 한다.",
    "d06": "해외 출장 식비는 일비에 포함되며, 일비는 1일 60달러를 정액으로 지급한다.",
    "d07": "업무 시스템의 비밀번호는 90일마다 변경해야 한다.",
    "d08": "보안팀은 업무용 노트북을 180일마다 점검한다.",
    "d10": "조부모가 사망하면 경조 휴가 3일을 받는다. 경조 휴가는 연차에서 차감하지 않는다.",
    "d12": "질병으로 쉬는 것은 병가로 연 10일까지 쓸 수 있고, 병가는 연차에서 차감하지 않는다.",
    "d13": "연장 근무를 하면 원할 경우 같은 시간만큼 보상 휴가를 받을 수 있고, 보상 휴가는 발생일부터 3개월 이내에 써야 한다.",
    "d19": "자가용으로 출장을 가면 1킬로미터당 250원의 유류비를 지급한다.",
}
OUT = Path("data/ragas_samples.jsonl")


async def main() -> None:
    chain = build_rag_chain(k=4)
    items = [it for it in load_dataset() if it["id"] in REFERENCES]
    states = await chain.abatch([{"question": it["question"]} for it in items])
    with OUT.open("w", encoding="utf-8") as f:
        for item, state in zip(items, states):
            answer, _ = state["answer"]
            sample = {
                "id": item["id"],
                "user_input": item["question"],
                "retrieved_contexts": [d.page_content for d in state["docs"]],
                "response": answer.answer,
                "reference": REFERENCES[item["id"]],
            }
            f.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(f"{len(items)}개 저장: {OUT}")


asyncio.run(main())