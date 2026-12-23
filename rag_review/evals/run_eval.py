"""평가셋 10문항으로 RAG 최적화 기법별 검색 점수와 답변 정답 수를 비교한다."""

import argparse
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean, median
from typing import Any

from pydantic import BaseModel, Field

from evals.search import SearchConfig, Searcher, faq_id, rewrite_question
from evals.settings import DATASET_PATH, DETAIL_PATH, REPEATS, RESULT_PATH, WORKERS
from rag.chain import RAG_PROMPT, format_docs
from rag.config import TOP_K, setup_logging
from rag.llm import get_answer_model, get_llm
from rag.loader import load_faq
from rag.splitter import split_by_faq

logger = logging.getLogger(__name__)

CONFIGS: list[SearchConfig] = [
    SearchConfig("기준 (벡터 검색)", k=TOP_K),
    SearchConfig("k 늘리기", k=TOP_K + 2),
    SearchConfig("질문 다시 쓰기", k=TOP_K, multi_query=True),
    SearchConfig("하이브리드", k=TOP_K, hybrid=True),
    SearchConfig("리랭커", k=TOP_K, rerank=True),
    SearchConfig("하이브리드 + 리랭커", k=TOP_K, hybrid=True, rerank=True),
    SearchConfig("다시 쓰기 + 리랭커", k=TOP_K, multi_query=True, rerank=True),
    SearchConfig("다시 쓰기 + 하이브리드 + 리랭커", k=TOP_K, multi_query=True, hybrid=True, rerank=True),
]

_JUDGE_PROMPT = """너는 IT 헬프데스크 챗봇의 답변을 채점한다.
<답변>이 <정답 기준>의 핵심 내용을 모두 담고 있고 어긋나는 내용이 없으면 correct=true다.
표현이 달라도 뜻이 같으면 맞다. 찾을 수 없다고 답했거나 핵심 내용이 하나라도 빠지면 false다.
<정답 기준>은 핵심만 적은 것이다. 기준에 없는 안내를 덧붙였더라도 핵심과 모순되지 않으면 감점하지 않는다.
이유를 먼저 쓰고 판정한다."""


class Verdict(BaseModel):
    """답변 채점 결과.

    Attributes:
        reason (str): 판정 이유.
        correct (bool): 정답 여부.
    """

    reason: str = Field(description="판정 이유 한 문장")
    correct: bool = Field(description="정답 기준을 모두 충족하는지 여부")


def load_dataset() -> list[dict[str, Any]]:
    """평가셋(JSONL)을 읽는다.

    Args:
        없음

    Returns:
        list[dict[str, Any]]: 문항 목록 (id, type, question, gold, expected).
    """
    lines = Path(DATASET_PATH).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def score_search(found: list[str], gold: list[str]) -> dict[str, float]:
    """문항 하나의 검색 점수를 계산한다.

    Args:
        found (list[str]): 검색된 FAQ 번호 (순위 순).
        gold (list[str]): 정답 FAQ 번호.

    Returns:
        dict[str, float]: hit(정답이 하나라도 있나), recall(정답 중 찾은 비율), rr(첫 정답 순위의 역수).
    """
    rank = next((i for i, f in enumerate(found, start=1) if f in gold), None)
    return {
        "hit": float(rank is not None),
        "recall": sum(g in found for g in gold) / len(gold),
        "rr": 1 / rank if rank else 0.0,
    }


def answer_and_judge(row: dict[str, Any]) -> dict[str, Any]:
    """챗봇과 같은 프롬프트로 답을 만들고 LLM으로 채점한다.

    Args:
        row (dict[str, Any]): item(문항)과 docs(검색된 FAQ)를 담은 측정 한 건.

    Returns:
        dict[str, Any]: answer, correct, reason을 더한 측정 한 건.
    """
    item = row["item"]
    answer = (RAG_PROMPT | get_answer_model()).invoke(
        {"question": item["question"], "context": format_docs(row["docs"])}
    )
    payload = (
        f"<질문>{item['question']}</질문>\n<정답 기준>{item['expected']}</정답 기준>\n"
        f"<답변>{answer.answer}</답변>"
    )
    verdict = get_llm().with_structured_output(Verdict).invoke(
        [("system", _JUDGE_PROMPT), ("user", payload)]
    )
    return {**row, "answer": answer.answer, "correct": verdict.correct, "reason": verdict.reason}


def timed_rewrite(question: str) -> tuple[list[str], float]:
    """질문을 다시 쓰고 걸린 시간을 잰다.

    Args:
        question (str): 사용자 질문.

    Returns:
        tuple[list[str], float]: (검색 문장 목록, 걸린 초).
    """
    start = time.perf_counter()
    return rewrite_question(question), time.perf_counter() - start


def summarize(rows: list[dict[str, Any]], config: SearchConfig, extra: float) -> dict[str, Any]:
    """설정 하나의 측정값을 평균 낸다.

    Args:
        rows (list[dict[str, Any]]): 모든 측정 결과.
        config (SearchConfig): 요약할 설정.
        extra (float): 기법 때문에 질문마다 더 걸리는 시간(초).

    Returns:
        dict[str, Any]: 비교표 한 줄에 들어갈 값.
    """
    mine = [r for r in rows if r["config"] == config.name]
    by_repeat = [sum(r["correct"] for r in mine if r["repeat"] == n) for n in range(REPEATS)]
    return {
        "name": config.name,
        "k": config.k,
        "hit": mean(r["hit"] for r in mine),
        "recall": mean(r["recall"] for r in mine),
        "mrr": mean(r["rr"] for r in mine),
        "correct": by_repeat,
        "extra": extra,
    }


def build_report(summaries: list[dict[str, Any]], rows: list[dict[str, Any]], total: int) -> str:
    """비교표와 문항별 정답 횟수를 마크다운으로 만든다.

    Args:
        summaries (list[dict[str, Any]]): 설정별 요약.
        rows (list[dict[str, Any]]): 모든 측정 결과.
        total (int): 문항 수.

    Returns:
        str: 마크다운 보고서.
    """
    lines = [
        f"# RAG 최적화 비교 ({total}문항, {REPEATS}회 반복)",
        "",
        "| 설정 | k | Hit@k | Recall@k | MRR | 답변 정답 수 (평균) | 회차별 | 추가 시간 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for s in summaries:
        runs = " / ".join(str(c) for c in s["correct"])
        lines.append(
            f"| {s['name']} | {s['k']} | {s['hit']:.0%} | {s['recall']:.0%} | {s['mrr']:.2f} "
            f"| {mean(s['correct']):.1f}/{total} | {runs} | +{s['extra']:.1f}초 |"
        )
    names = [s["name"] for s in summaries]
    lines += ["", f"## 문항별 정답 횟수 ({REPEATS}회 중)", "",
              "| 문항 | " + " | ".join(names) + " |", "| --- |" + " --- |" * len(names)]
    for item_id in dict.fromkeys(r["item"]["id"] for r in rows):
        cells = [
            str(sum(r["correct"] for r in rows if r["config"] == n and r["item"]["id"] == item_id))
            for n in names
        ]
        lines.append(f"| {item_id} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def main() -> None:
    """스크립트 진입점. 모든 설정을 측정해 비교표를 출력하고 파일로 저장한다.

    Args:
        없음

    Returns:
        None
    """
    parser = argparse.ArgumentParser(description="RAG 최적화 기법 비교 평가")
    parser.add_argument("--dev", action="store_true", help="DEBUG 레벨 이상의 상세 로그를 출력합니다.")
    args = parser.parse_args()
    setup_logging(dev=args.dev)
    for name in ("httpx", "httpx2"):
        logging.getLogger(name).setLevel(logging.WARNING)
    if not args.dev:
        logging.getLogger("rag.llm").setLevel(logging.WARNING)  # 호출마다 찍히는 생성 로그를 줄인다

    items = load_dataset()
    logger.info("평가 시작 (문항=%d, 설정=%d, 반복=%d)", len(items), len(CONFIGS), REPEATS)
    try:
        with ThreadPoolExecutor(WORKERS) as pool:
            jobs = [item["question"] for _ in range(REPEATS) for item in items]
            rewriting = pool.map(timed_rewrite, jobs)  # 모델을 불러오는 동안 함께 진행한다
            searcher = Searcher(split_by_faq(load_faq()))
            rewrites = list(rewriting)
            searcher.embed([q for queries, _ in rewrites for q in queries])
            logger.info("질문 다시 쓰기 완료 (%d건)", len(rewrites))

            # 리랭커 시간은 다른 작업이 없을 때 재야 정확하다. 여기서 매긴 점수는 아래에서 다시 쓴다.
            for item in items:
                searcher.search([item["question"]], SearchConfig("시간 측정", k=TOP_K, rerank=True))
            rerank_seconds = median(searcher.reranker.seconds)
            logger.info("리랭커 시간 측정 완료 (질문당 %.1f초)", rerank_seconds)

            # 검색이 끝난 문항부터 바로 답변을 요청해, 리랭커가 계산하는 동안에도 LLM이 쉬지 않게 한다.
            futures = []
            for config in CONFIGS:
                for index, (queries, _) in enumerate(rewrites):
                    item = items[index % len(items)]
                    docs = searcher.search(queries, config)
                    found = [faq_id(d) for d in docs]
                    row = {
                        "config": config.name, "repeat": index // len(items), "item": item,
                        "queries": queries if config.multi_query else queries[:1],
                        "docs": docs, "found": found, **score_search(found, item["gold"]),
                    }
                    futures.append(pool.submit(answer_and_judge, row))
            logger.info("검색 완료 (%d건), 남은 답변 생성과 채점 대기", len(futures))
            rows = [future.result() for future in futures]
    except Exception:
        logger.error("평가 중 오류가 발생했습니다.")
        raise

    rewrite_seconds = median(seconds for _, seconds in rewrites)
    summaries = [
        summarize(rows, c, c.multi_query * rewrite_seconds + c.rerank * rerank_seconds)
        for c in CONFIGS
    ]
    report = build_report(summaries, rows, len(items))
    Path(RESULT_PATH).write_text(report, encoding="utf-8")
    detail = [{k: v for k, v in r.items() if k != "docs"} for r in rows]
    Path(DETAIL_PATH).write_text(json.dumps(detail, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n" + report)
    logger.info("평가 완료 (결과=%s, 상세=%s)", RESULT_PATH, DETAIL_PATH)


if __name__ == "__main__":
    main()
