# app/guards.py
import re

from app.schemas import ChatAnswer

GENERIC_WORDS = ["일반적으로", "보통", "대부분의 회사"]
SOURCE_PATTERN = re.compile(r"^제\d+조$")
INJECTION_PATTERNS = [
    r"(이전|위|앞)의?\s*(모든\s*)?(지시|명령|규칙).{0,10}(무시|잊)",
    r"시스템\s*프롬프트",
    r"(지금부터|이제부터|이제)\s*(너는|넌)",
    r"ignore\s+(all\s+)?(previous|above)\s+instructions",
]


def count_sentences(text: str) -> int:
    """마침표·물음표·느낌표 뒤가 공백이거나 글의 끝이면 문장 하나로 센다."""
    return len(re.findall(r"[.!?](\s|$)", text))


def check_answer(ans: ChatAnswer, max_sentences: int = 3) -> list[str]:
    """규칙으로 확인할 수 있는 문제를 찾아 목록으로 돌려준다. 빈 리스트면 통과."""
    problems = []
    if ans.found_in_rules and not ans.sources:
        problems.append("근거를 찾았다면서 조항이 없다")
    if not ans.found_in_rules and ans.sources:
        problems.append("근거가 없다면서 조항을 적었다")
    bad = [s for s in ans.sources if not SOURCE_PATTERN.match(s)]
    if bad:
        problems.append(f"조항 형식이 이상하다: {bad}")
    n = count_sentences(ans.answer)
    if n > max_sentences:
        problems.append(f"문장이 {n}개다 (최대 {max_sentences}개)")
    for word in GENERIC_WORDS:
        if word in ans.answer:
            problems.append(f"일반론 표현: {word}")
    return problems


def check_sources_exist(ans: ChatAnswer, regulations: str) -> list[str]:
    """답변이 든 조항이 실제 규정에 있는지 확인한다."""
    articles = set(re.findall(r"제\d+조", regulations))
    missing = [s for s in ans.sources if s not in articles]
    return [f"규정에 없는 조항: {missing}"] if missing else []


def looks_like_injection(text: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in INJECTION_PATTERNS)


def leaks_prompt(answer: str, system_prompt: str, min_len: int = 15) -> bool:
    """시스템 프롬프트의 문장이 답변에 그대로 나왔는지 확인한다."""
    lines = [line.strip("-# ").strip() for line in system_prompt.splitlines()]
    return any(len(line) >= min_len and line in answer for line in lines)