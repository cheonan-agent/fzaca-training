# app/agent/tools.py — 에이전트가 쓰는 도구 (STEP 05)
import os
from datetime import date, timedelta

from langchain_core.tools import BaseTool, tool
from pydantic import BaseModel, Field

from app.llm import chat_model
from app.rag.chain import build_retriever, format_docs
from app.config import HR_DB_PATH, RAG_CHECK

import sqlite3
from contextlib import closing


# 도전 — app/agent/tools.py에 추가 
from pydantic import BaseModel, Field
from app.llm import chat_model

class Todo(BaseModel):
    item: str = Field(description="해야 할 일")
    deadline: str = Field(description="기한. 없으면 '없음'")
    article: str = Field(description="근거 조항 번호. 예: 제43조")


class Checklist(BaseModel):
    todos: list[Todo]


checklist_model = chat_model.with_structured_output(Checklist)


@tool
async def rule_checklist(topic: str) -> str:
    """주제(예: '출장 다녀와서 할 일')에 관한 규정을 찾아 '해야 할 일' 목록(항목 · 기한 · 근거 조항)을 만든다.
    절차를 한눈에 정리해 달라는 질문에 쓴다."""
    rules = await search_rules.ainvoke({"query": topic})
    result = await checklist_model.ainvoke([
        {"role": "system", "content": f"아래 규정만 근거로 해야 할 일을 뽑는다. 규정에 없는 일은 넣지 않는다.\n{rules}"},
        {"role": "user", "content": topic},
    ])
    return "\n".join(f"- {t.item} (기한: {t.deadline}, {t.article})" for t in result.todos) or "해당하는 규정이 없다"


WEEKDAYS = "월화수목금토일"


def _fmt(d: date) -> str:
    return f"{d.isoformat()} ({WEEKDAYS[d.weekday()]}요일)"


# ── 1장: 계산 도구 ─────────────────────────────────────────────
@tool
def add_business_days(start: str, days: int) -> str:
    """start 날짜(YYYY-MM-DD)에서 영업일 days일 뒤의 날짜를 계산한다.
    '5영업일 이내'처럼 규정의 기한을 실제 날짜로 바꿀 때 쓴다.
    토요일·일요일·창립기념일(3월 15일)은 뺀다. 공휴일 목록은 없으므로, 공휴일이 끼면 직원에게 확인하라고 안내한다."""
    try:
        d = date.fromisoformat(start)
    except ValueError:
        return f"날짜 형식이 잘못됐다: {start} — YYYY-MM-DD로 넣어야 한다"
    if not 0 <= days <= 60:
        return "days는 0~60 사이여야 한다"
    left = days
    while left > 0:
        d += timedelta(days=1)
        if d.weekday() < 5 and (d.month, d.day) != (3, 15):  # 월~금, 창립기념일 제외 (제3조 · 제5조)
            left -= 1
    return _fmt(d)


@tool
def today() -> str:
    """오늘 날짜와 요일을 알려 준다. '오늘', '내일', '이번 주'처럼 기준 날짜가 필요한 질문에서 먼저 쓴다."""
    return _fmt(date.today())


@tool
def count_business_days(start: str, end: str) -> str:
    """start부터 end까지(YYYY-MM-DD, 양 끝 포함) 영업일이 며칠인지 센다.
    '이번 달 영업일이 며칠이야?'처럼 기간 안의 근무일 수를 물을 때 쓴다. 토·일·창립기념일(3월 15일)은 뺀다."""
    try:
        d, last = date.fromisoformat(start), date.fromisoformat(end)
    except ValueError:
        return "날짜 형식이 잘못됐다 — YYYY-MM-DD로 넣어야 한다"
    if last < d:
        return "end가 start보다 앞이다"
    count = 0
    while d <= last:
        if d.weekday() < 5 and (d.month, d.day) != (3, 15):
            count += 1
        d += timedelta(days=1)
    return f"{start} ~ {end} 영업일 {count}일 (공휴일은 빼지 않았다)"


# app/agent/tools.py — 1장 도구 아래에 추가
# ── 4장: 내 RAG를 도구로 ──────────────────────────────────────
_retriever = None  # 처음 부를 때 만든다 (벡터 DB · 키워드 검색 준비)
_checked = None  # STEP 06: 채점하며 다시 찾는 검색 그래프


@tool
async def search_rules(query: str) -> str:
    """에이랩 사내 규정(취업규칙)에서 관련 조항을 찾아 원문을 돌려준다.
    연차·휴가·근무시간·출장·보안·교육·복리후생처럼 회사 제도를 묻는 질문이면 답하기 전에 반드시 쓴다.
    query에는 규정 용어를 쓴 짧은 검색 문장을 넣는다(예: '조부모 사망 경조 휴가').
    질문에 주제가 여러 개면 주제마다 따로 부른다."""
    global _retriever, _checked
    if _retriever is None:
        _retriever = build_retriever()  # STEP 04에서 만든 검색기 그대로 (.env 설정을 따른다)
    if RAG_CHECK:  # STEP 06 2장: 채점 → 쓸모없으면 질문을 바꿔 다시 찾는다
        if _checked is None:
            from app.graph.self_rag import build_checked_retriever

            _checked = build_checked_retriever(search=_retriever)
        state = await _checked.ainvoke({"question": query})
        docs = state["kept"]
    else:
        docs = await _retriever.ainvoke(query)
    return format_docs(docs) if docs else "관련 조항을 찾지 못했다"


# ── 5장: 개인 정보 조회 도구 (읽기 전용) ─────────────────────────
def make_hr_tools(employee_id: str) -> list[BaseTool]:
    """질문한 직원 한 명만 조회하는 도구를 만든다. 직원 번호는 LLM이 아니라 서버가 정한다(클로저)."""

    @tool
    def my_leave() -> str:
        """질문한 직원 본인의 올해 연차 현황(부여·사용·남은 일수)과 최근 사용 내역을 조회한다.
        입사일과 부서도 함께 돌려준다.
        '내 연차 며칠 남았어?'처럼 본인 기록을 묻는 질문에 쓴다. 
        근속 연수에 따라 정해지는 제도(리프레시 휴가 등)의 대상인지 물을 때도 먼저 쓴다.
        제도 설명(신청 기한 등)은 search_rules로 찾는다."""
        with closing(sqlite3.connect(f"file:{HR_DB_PATH}?mode=ro", uri=True)) as conn:  # mode=ro: 읽기 전용
            person = conn.execute(
                "SELECT name, dept, join_date FROM employees WHERE employee_id = ?", (employee_id,)
            ).fetchone()
            if person is None:
                return "직원 기록을 찾지 못했다"
            year = date.today().year
            granted = conn.execute(
                "SELECT days FROM leave_grant WHERE employee_id = ? AND year = ?", (employee_id, year)
            ).fetchone()
            rows = conn.execute(
                "SELECT use_date, kind, days FROM leave_usage WHERE employee_id = ? AND use_date LIKE ? ORDER BY use_date",
                (employee_id, f"{year}-%"),
            ).fetchall()
        granted_days = granted[0] if granted else 0
        used = sum(r[2] for r in rows)
        recent = ", ".join(f"{r[0]} {r[1]} {r[2]:g}일" for r in rows[-3:]) or "없음"
        return (
            f"{person[0]}({person[1]}, 입사 {person[2]}) — {year}년 연차 부여 {granted_days:g}일, "
            f"사용 {used:g}일, 남은 일수 {granted_days - used:g}일. 최근 사용: {recent}"
        )

    # ── STEP 06 4장: 쓰기 도구 (사람 승인 뒤에만 실행된다) ───────────
    @tool
    def submit_leave_request(start: str, days: float, reason: str) -> str:
        """질문한 직원 본인의 연차를 실제로 신청한다(인사 DB에 신청 기록을 남긴다).
        직원이 '연차 신청해 줘'처럼 신청을 분명히 부탁하고 시작일 · 일수가 정해졌을 때만 쓴다.
        날짜나 일수가 분명하지 않으면 부르지 말고 먼저 묻는다. 실행 전에 시스템이 직원에게 승인을 받는다.
        start는 YYYY-MM-DD, days는 0.5 단위(반차 0.5)다."""
        try:
            start_day = date.fromisoformat(start)
        except ValueError:
            return f"날짜 형식이 잘못됐다: {start} — YYYY-MM-DD로 넣어야 한다"
        if days <= 0 or days * 2 != int(days * 2):
            return "days는 0.5 단위의 양수여야 한다"
        if (start_day - date.today()).days < 3:  # 제26조: 사용 예정일 3일 전까지 신청
            return "신청하지 못했다: 연차는 사용 예정일 3일 전까지 신청해야 한다(제26조)"
        if start_day.weekday() >= 5:
            return "신청하지 못했다: 시작일이 주말이다. 연차는 근무일에 쓴다"
        with closing(sqlite3.connect(HR_DB_PATH)) as conn, conn:  # 쓰기 연결은 이 도구 안에서만 연다
            granted = conn.execute(
                "SELECT days FROM leave_grant WHERE employee_id = ? AND year = ?", (employee_id, start_day.year)
            ).fetchone()
            used = conn.execute(
                "SELECT COALESCE(SUM(days), 0) FROM leave_usage WHERE employee_id = ? AND use_date LIKE ?",
                (employee_id, f"{start_day.year}-%"),
            ).fetchone()[0]
            pending = conn.execute(
                "SELECT COALESCE(SUM(days), 0) FROM leave_requests WHERE employee_id = ? AND status = '신청' AND start_date LIKE ?",
                (employee_id, f"{start_day.year}-%"),
            ).fetchone()[0]
            left = (granted[0] if granted else 0) - used - pending
            if days > left:
                return f"신청하지 못했다: 남은 연차({left:g}일)보다 많다"
            cur = conn.execute(
                "INSERT INTO leave_requests (employee_id, start_date, days, reason, status, created_at) "
                "VALUES (?, ?, ?, ?, '신청', datetime('now', 'localtime'))",
                (employee_id, start, days, reason),
            )
        return f"연차 신청 완료 — 신청 번호 {cur.lastrowid}, {start}부터 {days:g}일, 사유: {reason}. 부서장 승인을 기다린다."

    @tool
    def cancel_leave_request(request_id: int) -> str:
        """질문한 직원 본인이 낸 연차 신청 하나를 취소한다. 신청 번호(request_id)는 신청 완료 안내에 나온 번호다.
        실행 전에 시스템이 직원에게 승인을 받는다."""
        with closing(sqlite3.connect(HR_DB_PATH)) as conn, conn:
            cur = conn.execute(
                "UPDATE leave_requests SET status = '취소' WHERE request_id = ? AND employee_id = ? AND status = '신청'",
                (request_id, employee_id),  # 본인 것 · 아직 '신청' 상태인 것만
            )
        return f"신청 번호 {request_id}를 취소했다" if cur.rowcount else f"취소할 수 있는 신청 {request_id}이 없다"

    return [my_leave, submit_leave_request, cancel_leave_request]


# app/agent/tools.py — 파일 끝에 추가
# ── 5장: 웹 검색 (키가 있을 때만) ─────────────────────────────
def make_web_search() -> list[BaseTool]:
    """TAVILY_API_KEY가 있으면 웹 검색 도구를 돌려준다. 없으면 빈 리스트(도구 없이 돈다)."""
    if not os.getenv("TAVILY_API_KEY"):
        return []
    from langchain_tavily import TavilySearch  # 키가 있을 때만 불러온다

    return [
        TavilySearch(
            max_results=3,
            name="web_search",
            description=(
                "인터넷에서 최신 공개 정보를 찾는다. 법정 공휴일·법령·일반 상식처럼 사내 규정에 없는 정보에만 쓴다. "
                "회사 제도 질문에는 쓰지 않는다(search_rules를 쓴다)."
            ),
        )
    ]
