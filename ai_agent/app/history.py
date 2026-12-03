# app/history.py
import logging

import tiktoken

logger = logging.getLogger(__name__)

try:
    _encoder = tiktoken.get_encoding("o200k_base")
except Exception:  # 규칙 파일을 내려받지 못한 경우 (회사 네트워크 등)
    _encoder = None
    logger.warning("tiktoken을 쓸 수 없어 글자 수로 토큰을 어림한다")

MESSAGE_OVERHEAD = 4  # 메시지마다 role 표시 등으로 붙는 토큰 (근사치)

Message = dict[str, str]


def count_tokens(text: str) -> int:
    if _encoder is None:
        return len(text)  # 한국어는 대략 글자 1개가 토큰 1개 안팎
    return len(_encoder.encode(text))


def count_messages(messages: list[Message]) -> int:
    return sum(count_tokens(m["content"]) + MESSAGE_OVERHEAD for m in messages)


def trim_by_tokens(messages: list[Message], budget: int) -> list[Message]:
    """system 메시지는 항상 남기고, 최근 메시지부터 예산 안에 들어가는 만큼 남긴다."""
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]

    used = count_messages(system)
    kept: list[Message] = []
    for m in reversed(rest):
        cost = count_messages([m])
        if used + cost > budget:
            break
        kept.append(m)
        used += cost
    kept.reverse()

    if not kept and rest:
        logger.warning("마지막 메시지 하나가 예산(%d토큰)보다 크다", budget)
        kept = [rest[-1]]

    while len(kept) > 1 and kept[0]["role"] == "assistant":
        kept.pop(0)

    return system + kept


# 도전 — app/history.py에 추가
def trim_by_turns(messages: list[Message], max_turns: int) -> list[Message]:
    """system과 마지막 질문은 남기고, 그 앞의 질문·답변 쌍을 max_turns개만 남긴다."""
    system = [m for m in messages if m["role"] == "system"]
    rest = [m for m in messages if m["role"] != "system"]
    last = rest[-1:] if rest and rest[-1]["role"] == "user" else []
    history = rest[: len(rest) - len(last)]
    kept = history[-max_turns * 2 :] if max_turns > 0 else []
    return system + kept + last