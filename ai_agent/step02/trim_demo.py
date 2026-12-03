# step02/trim_demo.py
from app.config import SYSTEM_PROMPT
from app.history import count_messages, trim_by_tokens, trim_by_turns

messages = [{"role": "system", "content": SYSTEM_PROMPT}]
turns = [
    ("저 입사한 지 8개월 됐어요.", "네, 입사 8개월 차시군요. 무엇을 도와드릴까요?"),
    ("출장 보고서는 언제까지 내요?", "규정에서 찾을 수 없습니다. 인사팀에 문의해 주세요."),
    ("비밀번호는 얼마마다 바꿔요?", "규정에서 찾을 수 없습니다. 인사팀에 문의해 주세요."),
]
for q, a in turns:
    messages += [{"role": "user", "content": q}, {"role": "assistant", "content": a}]
messages.append({"role": "user", "content": "그럼 저 연차 며칠 남았어요?"})

print(f"전체: {len(messages)}개, {count_messages(messages)}토큰")
for budget in [1000, 300, 220]:
    trimmed = trim_by_tokens(messages, budget)
    first_user = next(m["content"] for m in trimmed if m["role"] == "user")
    print(f"예산 {budget:>4}: {len(trimmed)}개, {count_messages(trimmed)}토큰 | 첫 질문: {first_user}")


# system과 마지막 질문 1개 + 그 앞 질문·답변 2쌍만 남는다
trimmed = trim_by_turns(messages, 2)
print(trimmed)