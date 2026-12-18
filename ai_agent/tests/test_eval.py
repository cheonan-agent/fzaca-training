# tests/test_eval.py — 실제 LLM을 호출하는 평가 (비용이 든다)
import asyncio
import os

from app.config import TOP_K
from app.rag.store import get_vectorstore
from app.rag.chain import build_retriever
from evals.run_eval import load_dataset, run_all, summarize

MIN_PASS_RATE = float(os.getenv("MIN_PASS_RATE", "0.8"))


def test_eval_pass_rate():
    retriever = build_retriever()  # v0.4: 챗봇과 같은 설정(.env)으로 검색한다
    results = asyncio.run(run_all(load_dataset(), runs=1, retriever=retriever))[0]
    summary = summarize(results)
    failed = [r["id"] for r in results if not r["judge"]]
    assert summary["schema"] == 1.0, f"스키마 실패: {failed}"
    assert summary["overall"] >= MIN_PASS_RATE, f"통과율 {summary['overall']:.0%}, 실패: {failed}"