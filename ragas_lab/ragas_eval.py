# ragas_lab/ragas_eval.py — RAGAS 네 지표로 표본 채점하기 (LLM 호출 비용이 든다)
import csv
import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI
from ragas.embeddings import OpenAIEmbeddings
from ragas.llms import llm_factory
from ragas.metrics.collections import AnswerRelevancy, ContextPrecision, ContextRecall, Faithfulness

load_dotenv()
client = AsyncOpenAI()
llm = llm_factory("gpt-6-luna", client=client)  # 채점에 쓸 LLM
embeddings = OpenAIEmbeddings(client=client, model="text-embedding-3-small")  # 답변 관련성에서 쓴다

faithfulness = Faithfulness(llm=llm)  # 답이 검색된 조항에 근거하나 (충실도)
relevancy = AnswerRelevancy(llm=llm, embeddings=embeddings)  # 답이 질문에 맞나(답변 관련성)
precision = ContextPrecision(llm=llm)  # 쓸모 있는 조항이 위쪽에 있나 (모범 답안 기준)
recall = ContextRecall(llm=llm)  # 모범 답안에 필요한 내용을 검색이 다 가져왔나


async def score(s: dict) -> dict:
    f, r, p, c = await asyncio.gather(
        faithfulness.ascore(user_input=s["user_input"], response=s["response"], retrieved_contexts=s["retrieved_contexts"]),
        relevancy.ascore(user_input=s["user_input"], response=s["response"]),
        precision.ascore(user_input=s["user_input"], reference=s["reference"], retrieved_contexts=s["retrieved_contexts"]),
        recall.ascore(user_input=s["user_input"], retrieved_contexts=s["retrieved_contexts"], reference=s["reference"]),
    )
    return {"id": s["id"], "faithfulness": f.value, "relevancy": r.value, "precision": p.value, "recall": c.value}


async def main() -> None:
    lines = Path("ragas_samples.jsonl").read_text(encoding="utf-8").splitlines()
    samples = [json.loads(line) for line in lines if line.strip()]
    rows = [await score(s) for s in samples]  # 한 표본씩 (표본 하나에 LLM을 여러 번 부른다)
    keys = ["faithfulness", "relevancy", "precision", "recall"]
    print(f"{'id':<5}" + "".join(f"{k:>14}" for k in keys))
    for r in rows:
        print(f"{r['id']:<5}" + "".join(f"{r[k]:>14.2f}" for k in keys))
    print(f"{'평균':<4}" + "".join(f"{sum(r[k] for r in rows) / len(rows):>14.2f}" for k in keys))
    with open("ragas_result.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["id", *keys, "weakest"])
        for r in rows:
            weakest = min(keys, key=lambda k: r[k])  # 값이 가장 작은 지표 이름
            writer.writerow([r["id"], *[f"{r[k]:.2f}" for k in keys], weakest])
    print("저장: ragas_result.csv")


asyncio.run(main())