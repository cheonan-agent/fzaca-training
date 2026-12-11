# tests/test_eval.py — 실제 LLM을 호출하는 평가 (비용이 든다)
import asyncio
import os

from app.config import TOP_K
from app.rag.store import get_vectorstore
from evals.run_eval import load_dataset, run_all, summarize

MIN_PASS_RATE = float(os.getenv("MIN_PASS_RATE", "0.8"))


def test_eval_pass_rate():
    retriever = get_vectorstore().as_retriever(search_kwargs={"k": TOP_K})  # v0.3부터는 검색한 조항을 근거로 답한다
    results = asyncio.run(run_all(load_dataset(), runs=1, retriever=retriever))[0]
    summary = summarize(results)
    failed = [r["id"] for r in results if not r["judge"]]
    assert summary["schema"] == 1.0, f"스키마 실패: {failed}"
    assert summary["overall"] >= MIN_PASS_RATE, f"통과율 {summary['overall']:.0%}, 실패: {failed}"