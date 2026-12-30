# evals/agent_eval.py — 에이전트 평가: 도구를 맞게 골랐나 + 물어야 할 때 물었나 + 답이 규칙을 지켰나 (LLM 호출 비용이 든다)
import argparse
import asyncio
import json
import shutil
import sqlite3
import tempfile
import time
import uuid
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta
from pathlib import Path

from langgraph.checkpoint.memory import InMemorySaver

from app.agent import service
from app.agent import tools as agent_tools
from app.agent.service import resume_agent, run_agent
from app.config import HR_DB_PATH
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


def next_monday() -> str:
    """2주 뒤 첫 월요일. 문항의 {MON} 자리에 넣는다 (3일 전 규칙 · 주말에 걸리지 않게)"""
    d = date.today() + timedelta(days=14)
    return (d + timedelta(days=(7 - d.weekday()) % 7)).isoformat()


def requested_days(employee_id: str) -> float:
    """평가용 DB에 그 직원의 신청이 며칠 들어갔나"""
    with closing(sqlite3.connect(agent_tools.HR_DB_PATH)) as conn:
        return conn.execute("SELECT COALESCE(SUM(days), 0) FROM leave_requests WHERE employee_id = ?", (employee_id,)).fetchone()[0]


def grade_hitl(case: dict, asked: list[str], days: float) -> list[str]:
    """승인 채점. 물어야 할 때 물었나, 묻지 말아야 할 때 묻지 않았나, 결정대로 저장됐나."""
    fails = []
    if "expected_interrupt" in case:
        want = case["expected_interrupt"]
        if want and want not in asked:
            fails.append(f"'{want}' 승인 요청 없이 끝났다")
        if not want and asked:
            fails.append(f"묻기 전에 {asked}를 하려 했다")
    if "expected_request_days" in case and days != case["expected_request_days"]:
        fails.append(f"신청 {days:g}일 저장됨 (기대 {case['expected_request_days']:g}일)")
    return fails


async def evaluate(case: dict, limit: asyncio.Semaphore) -> dict:
    async with limit:
        start = time.perf_counter()
        employee = case.get("employee_id", "E001")
        thread = f"eval-{case['id']}-{uuid.uuid4().hex[:6]}"  # 문항마다 새 대화방
        asked = []
        try:
            out = await run_agent(case["question"].replace("{MON}", next_monday()), employee, thread, case.get("history"))
            for _ in range(3):  # 승인 요청이 오면 문항에 적힌 결정으로 답한다 (적혀 있지 않으면 거절)
                if not out["pending"]:
                    break
                asked.append(out["pending"]["tool"])
                decision = case.get("decision", {"type": "reject", "reason": "평가: 요청하지 않은 작업"})
                out = await resume_agent(decision, employee, thread)
        except Exception as e:  # 단계 상한 · API 오류도 실패로 기록하고 계속한다
            return {"id": case["id"], "tool_fails": [], "hitl_fails": [], "rule_fails": [f"실행 실패: {type(e).__name__}"],
                    "called": [], "seconds": time.perf_counter() - start, "answer": None}
        if out["answer"] is None:
            return {"id": case["id"], "tool_fails": [], "hitl_fails": ["승인 요청이 끝나지 않았다"], "rule_fails": [],
                    "called": [], "seconds": time.perf_counter() - start, "answer": None}
        called = [s["tool"] for s in out["steps"]]
        context = "\n\n".join(s["result"] for s in out["steps"]) or None  # 도구가 돌려준 글 = 답의 근거
        return {
            "id": case["id"], "called": called, "seconds": time.perf_counter() - start,
            "tool_fails": grade_tools(case, called),
            "hitl_fails": grade_hitl(case, asked, requested_days(employee)),
            "rule_fails": grade_rule(case, out["answer"], context),
            "answer": out["answer"].model_dump(),
        }


async def run_all(cases: list[dict], runs: int) -> list[list[dict]]:
    limit = asyncio.Semaphore(CONCURRENCY)
    results = []
    for _ in range(runs):
        with closing(sqlite3.connect(agent_tools.HR_DB_PATH)) as conn, conn:  # 회차마다 신청 기록을 비우고 시작한다
            conn.execute("DELETE FROM leave_requests")
        results.append(await asyncio.gather(*(evaluate(c, limit) for c in cases)))
    return results


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--label", default="v0.6-agent")
    args = parser.parse_args()

    cases = load_cases()
    db_copy = Path(tempfile.mkdtemp()) / "hr_eval.db"
    shutil.copy(HR_DB_PATH, db_copy)  # 신청 문항이 진짜 DB에 기록을 남기지 않게 복사본으로 평가한다
    agent_tools.HR_DB_PATH = db_copy  # (tests의 monkeypatch와 같은 방법)
    service.use_checkpointer(InMemorySaver())  # 평가 대화는 파일에 남기지 않는다
    runs = asyncio.run(run_all(cases, args.runs))  # asyncio.run은 한 번만 (STEP 05 실행 규칙)

    print(f"\n[{args.label}] {len(cases)}문항 × {args.runs}회")
    print(f"{'회차':<4} {'도구 선택':>8} {'승인':>6} {'규칙':>6} {'모두':>6} {'평균 도구 수':>10} {'문항당':>7}")
    for i, rows in enumerate(runs, 1):
        tool_ok = sum(not r["tool_fails"] for r in rows) / len(rows)
        hitl_ok = sum(not r["hitl_fails"] for r in rows) / len(rows)
        rule_ok = sum(not r["rule_fails"] for r in rows) / len(rows)
        all_ok = sum(not (r["tool_fails"] or r["hitl_fails"] or r["rule_fails"]) for r in rows) / len(rows)
        avg_calls = sum(len(r["called"]) for r in rows) / len(rows)
        avg_sec = sum(r["seconds"] for r in rows) / len(rows)
        print(f"{i:<4} {tool_ok:>8.0%} {hitl_ok:>6.0%} {rule_ok:>6.0%} {all_ok:>6.0%} {avg_calls:>10.1f} {avg_sec:>6.1f}초")

    print("\n실패한 문항 (1회차)")
    for r in runs[0]:
        fails = r["tool_fails"] + r["hitl_fails"] + r["rule_fails"]
        if fails:
            print(f"  {r['id']} 도구: {r['called']}")
            print(f"      {fails}")

    RESULT_DIR.mkdir(parents=True, exist_ok=True)
    out = RESULT_DIR / f"{datetime.now():%Y%m%d-%H%M%S}-{args.label}.json"
    out.write_text(json.dumps({"label": args.label, "runs": runs}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n결과 저장: {out}")


if __name__ == "__main__":
    main()
