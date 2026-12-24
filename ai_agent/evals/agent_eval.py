# evals/agent_eval.py — 에이전트 평가: 도구를 맞게 골랐나 + 답이 규칙을 지켰나 (LLM 호출 비용이 든다)
import argparse
import asyncio
import json
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from app.agent.service import run_agent
from evals.graders import grade_rule

CASES = Path("evals/agent_cases.jsonl")
RESULT_DIR = Path("evals/results")
CONCURRENCY = 3  # 에이전트는 문항마다 LLM을 여러 번 부르므로 동시 실행을 줄인다


def load_cases(path: Path = CASES) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def grade_tools(case: dict, called: list[str]) -> list[str]:
    """도구 선택 채점. expected_tools가 없으면 채점하지 않는다. '|'는 '둘 중 하나'다."""
    if "expected_tools" not in case:
        return []
    expected = case["expected_tools"]
    if not expected:
        return [f"도구를 쓰지 않아야 하는데 {called}를 썼다"] if called else []
    fails = [f"'{name}' 안 씀" for name in expected if not any(n in called for n in name.split("|"))]
    counts = Counter(called)
    for name, n in case.get("min_calls", {}).items():
        if counts[name] < n:
            fails.append(f"'{name}'를 {counts[name]}번 씀 (최소 {n}번)")
    return fails


async def evaluate(case: dict, limit: asyncio.Semaphore) -> dict:
    async with limit:
        start = time.perf_counter()
        try:
            out = await run_agent(case["question"], case.get("history", []), case.get("employee_id", "E001"))
        except Exception as e:  # 단계 상한 · API 오류도 실패로 기록하고 계속한다
            return {"id": case["id"], "tool_fails": [], "rule_fails": [f"실행 실패: {type(e).__name__}"],
                    "called": [], "seconds": time.perf_counter() - start, "answer": None}
        called = [s["tool"] for s in out["steps"]]
        context = "\n\n".join(s["result"] for s in out["steps"]) or None  # 도구가 돌려준 글 = 답의 근거
        return {
            "id": case["id"], "called": called, "seconds": time.perf_counter() - start,
            "tool_fails": grade_tools(case, called),
            "rule_fails": grade_rule(case, out["answer"], context),
            "answer": out["answer"].model_dump(),
        }


async def run_all(cases: list[dict], runs: int) -> list[list[dict]]:
    limit = asyncio.Semaphore(CONCURRENCY)
    return [await asyncio.gather(*(evaluate(c, limit) for c in cases)) for _ in range(runs)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--label", default="v0.5-agent")
    args = parser.parse_args()

    cases = load_cases()
    runs = asyncio.run(run_all(cases, args.runs))

    print(f"\n[{args.label}] {len(cases)}문항 × {args.runs}회")
    print(f"{'회차':<4} {'도구 선택':>8} {'규칙':>6} {'둘 다':>6} {'평균 도구 수':>10} {'문항당':>7}")
    for i, rows in enumerate(runs, 1):
        tool_ok = sum(not r["tool_fails"] for r in rows) / len(rows)
        rule_ok = sum(not r["rule_fails"] for r in rows) / len(rows)
        both = sum(not r["tool_fails"] and not r["rule_fails"] for r in rows) / len(rows)
        avg_calls = sum(len(r["called"]) for r in rows) / len(rows)
        avg_sec = sum(r["seconds"] for r in rows) / len(rows)
        print(f"{i:<4} {tool_ok:>8.0%} {rule_ok:>6.0%} {both:>6.0%} {avg_calls:>10.1f} {avg_sec:>6.1f}초")

    print("\n실패한 문항 (1회차)")
    for r in runs[0]:
        if r["tool_fails"] or r["rule_fails"]:
            print(f"  {r['id']} 도구: {r['called']}")
            print(f"      {r['tool_fails'] + r['rule_fails']}")

    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULT_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{args.label}.json"
    out.write_text(json.dumps({"label": args.label, "runs": runs}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n결과 저장: {out}")


if __name__ == "__main__":
    main()