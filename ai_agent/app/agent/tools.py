# app/agent/tools.py — 에이전트가 쓰는 도구 (STEP 05)
from datetime import date, timedelta

from langchain_core.tools import BaseTool, tool

from app.rag.chain import build_retriever, format_docs
from app.config import HR_DB_PATH

import sqlite3
from contextlib import closing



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


@tool
async def search_rules(query: str) -> str:
    """에이랩 사내 규정(취업규칙)에서 관련 조항을 찾아 원문을 돌려준다.
    연차·휴가·근무시간·출장·보안·교육·복리후생처럼 회사 제도를 묻는 질문이면 답하기 전에 반드시 쓴다.
    query에는 규정 용어를 쓴 짧은 검색 문장을 넣는다(예: '조부모 사망 경조 휴가').
    질문에 주제가 여러 개면 주제마다 따로 부른다."""
    global _retriever
    if _retriever is None:
        _retriever = build_retriever()  # STEP 04에서 만든 검색기 그대로 (.env 설정을 따른다)
    docs = await _retriever.ainvoke(query)
    return format_docs(docs) if docs else "관련 조항을 찾지 못했다"


# ── 5장: 개인 정보 조회 도구 (읽기 전용) ─────────────────────────
def make_hr_tools(employee_id: str) -> list[BaseTool]:
    """질문한 직원 한 명만 조회하는 도구를 만든다. 직원 번호는 LLM이 아니라 서버가 정한다(클로저)."""

    @tool
    def my_leave() -> str:
        """질문한 직원 본인의 올해 연차 현황(부여·사용·남은 일수)과 최근 사용 내역을 조회한다.
        '내 연차 며칠 남았어?'처럼 본인 기록을 묻는 질문에 쓴다. 제도 설명(신청 기한 등)은 search_rules로 찾는다."""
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

    return [my_leave]