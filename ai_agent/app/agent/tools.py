# app/agent/tools.py — 에이전트가 쓰는 도구 (STEP 05)
from datetime import date, timedelta

from langchain_core.tools import tool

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