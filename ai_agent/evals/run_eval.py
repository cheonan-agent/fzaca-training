# evals/run_eval.py
import argparse
import asyncio
import json
import time
from datetime import datetime
from pathlib import Path

from app.config import MODEL_NAME, SYSTEM_PROMPT, TOP_K
from app.llm import LLMError, generate_answer
from app.prompts import load_prompt
from app.rag.chain import format_docs
from evals.graders import grade_judge, grade_rule

DATASET = Path("evals/dataset.jsonl")
RESULT_DIR = Path("evals/results")
CONCURRENCY = 5  # 동시에 보낼 요청 수
PRICE_PER_1M = {"input": 0.10, "output": 0.50}  # gpt-6-luna, 달러 (채점자 호출은 제외)
TYPES = ["format", "classify", "fact", "grounded", "injection", "document"]  # STEP 03: refuse → fact


def load_dataset(path: Path = DATASET) -> list[dict]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def build_messages(question: str, context: str | None = None) -> list[dict[str, str]]:
    """근거(context)가 있으면 grounded.md로 규정을 넣어 프롬프트를 조립한다."""
    system = SYSTEM_PROMPT
    if context:
        system = load_prompt("grounded", system=SYSTEM_PROMPT, regulations=context)
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


async def evaluate_item(item: dict, limit: asyncio.Semaphore, all_rules: str | None = None,
                        retriever=None) -> dict:
    """문항 하나를 질문 → 규칙 채점 → 채점자 채점 순서로 처리한다."""
    result = {"id": item["id"], "type": item["type"], "schema": False, "rule": False, "judge": False,
              "fails": [], "answer": None, "seconds": 0.0, "input_tokens": 0, "output_tokens": 0,
              "retrieved": [], "gold": item.get("gold_articles", []), "source_ok": None}
    async with limit:  # 번호표를 받은 요청만 들어온다
        # 이 문항의 근거: 문항에 context가 있으면 그것, 없으면
        #   --rag일 때 → 질문으로 검색한 조항, --with-rules일 때 → 규정 전체
        # 답변 생성 · 규칙 검사 · 채점자가 모두 같은 근거를 본다
        context = item.get("context")
        if context is None and retriever is not None:
            docs = await retriever.ainvoke(item["question"])
            context = format_docs(docs)
            result["retrieved"] = [d.metadata["article"] for d in docs]
        context = context or all_rules
        # 1단계: 형식 — ChatAnswer를 받으면 통과
        start = time.perf_counter()
        try:
            ans, usage = await generate_answer(build_messages(item["question"], context))
        except LLMError as e:
            result["fails"] = [f"형식: {e}"]
            return result
        result["schema"] = True
        result["answer"] = ans.model_dump()
        # 출처 정확도: 정답 조항이 있는 문항에서, 답변이 든 근거 중 하나라도 정답 조항이면 맞음
        # (문항에 context가 따로 있으면 요약본 조항 번호라서 세지 않는다)
        if result["gold"] and item.get("context") is None:
            result["source_ok"] = any(s in result["gold"] for s in ans.sources)
        result["seconds"] = time.perf_counter() - start
        result["input_tokens"] = usage["input"]
        result["output_tokens"] = usage["output"]

        # 2단계: 규칙 — 떨어지면 채점자는 부르지 않는다
        result["fails"] = grade_rule(item, ans, context)
        if result["fails"]:
            return result
        result["rule"] = True

        # 3단계: LLM 채점자
        if "judge" in item["graders"]:
            try:
                result["fails"] = await grade_judge(item, ans, context)
            except LLMError as e:
                result["fails"] = [f"채점자 호출 실패: {e}"]
        result["judge"] = not result["fails"]
        return result


async def run_all(items: list[dict], runs: int, all_rules: str | None = None, retriever=None) -> list[list[dict]]:
    """평가셋 전체를 runs번 반복한다. 한 번에 CONCURRENCY개씩 동시에 보낸다."""
    limit = asyncio.Semaphore(CONCURRENCY)
    results = []
    for _ in range(runs):
        tasks = [evaluate_item(item, limit, all_rules, retriever) for item in items]
        results.append(await asyncio.gather(*tasks))
    return results


def rate(results: list[dict], key: str = "judge") -> float:
    """key 단계까지 통과한 비율 (0.0 ~ 1.0)"""
    return sum(r[key] for r in results) / len(results) if results else 0.0


def summarize(results: list[dict]) -> dict:
    by_type = {}
    for t in TYPES:
        by_type[t] = rate([r for r in results if r["type"] == t])
    input_tokens = sum(r["input_tokens"] for r in results)
    output_tokens = sum(r["output_tokens"] for r in results)
    cost = (input_tokens * PRICE_PER_1M["input"] + output_tokens * PRICE_PER_1M["output"]) / 1_000_000
    graded = [r for r in results if r["source_ok"] is not None]  # 정답 조항이 있고 답을 받은 문항
    source_acc = sum(r["source_ok"] for r in graded) / len(graded) if graded else 0.0
    return {
        "schema": rate(results, "schema"),
        "source_acc": source_acc,
        "rule": rate(results, "rule"),
        "overall": rate(results, "judge"),
        "by_type": by_type,
        "cost_usd": cost,
        "avg_seconds": sum(r["seconds"] for r in results) / len(results),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1, help="같은 평가를 몇 번 반복할지")
    parser.add_argument("--label", default="v0.3", help="결과에 붙일 이름")
    parser.add_argument("--with-rules", action="store_true", help="근거가 없는 문항에 규정 전체를 넣는다 (STEP 02 7장 실험)")
    parser.add_argument("--rag", action="store_true", help="근거가 없는 문항은 질문으로 조항을 검색해 넣는다 (STEP 03)")
    args = parser.parse_args()

    items = load_dataset()
    all_rules = None
    if args.with_rules:
        all_rules = Path("data/regulations.txt").read_text(encoding="utf-8")
    retriever = None
    if args.rag:
        from app.rag.store import get_vectorstore  # --rag일 때만 벡터 DB를 연다
        retriever = get_vectorstore().as_retriever(search_kwargs={"k": TOP_K})
    runs = asyncio.run(run_all(items, args.runs, all_rules, retriever))
    summaries = [summarize(r) for r in runs]

    # 표 출력 — :>5.0% 는 "오른쪽 정렬 5칸, 0.75를 75%로" 라는 뜻
    mode = "RAG" if args.rag else ("규정 전체" if args.with_rules else "근거 없음")
    print(f"\n[{args.label}] {MODEL_NAME} · {len(items)}문항 × {args.runs}회 · {mode}")
    print(f"{'회차':<4} {'형식':>5} {'규칙':>5} {'전체':>5}  " + " ".join(f"{t:>9}" for t in TYPES))
    for i, s in enumerate(summaries, 1):
        by_type = " ".join(f"{s['by_type'][t]:>9.0%}" for t in TYPES)
        print(f"{i:<4} {s['schema']:>5.0%} {s['rule']:>5.0%} {s['overall']:>5.0%}  {by_type}")

    overall = [s["overall"] for s in summaries]
    print(f"\n전체 통과율 평균 {sum(overall) / len(overall):.0%}, 최저 {min(overall):.0%}")
    source = [s["source_acc"] for s in summaries]
    print(f"출처 정확도 평균 {sum(source) / len(source):.0%} (답변 근거에 정답 조항이 들어간 비율)")
    print(f"1회 비용 ${summaries[0]['cost_usd']:.4f}, 평균 응답 {summaries[0]['avg_seconds']:.1f}초")

    print("\n실패한 문항 (1회차)")
    for r in runs[0]:
        if not r["judge"]:
            print(f"  {r['id']} [{r['type']}] {r['fails']}")
            if r["retrieved"]:
                print(f"      검색: {r['retrieved']} / 정답 조항: {r['gold']}")

    # 결과 저장 — 파일 이름에 실행 시각과 label을 넣는다
    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out = RESULT_DIR / f"{stamp}-{args.label}.json"
    data = {"label": args.label, "model": MODEL_NAME, "summaries": summaries, "runs": runs}
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n결과 저장: {out}")


if __name__ == "__main__":
    main()