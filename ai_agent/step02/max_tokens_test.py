# step02/max_tokens_test.py
from openai import OpenAI

from app.config import MODEL_NAME

client = OpenAI()

r = client.responses.create(
    model=MODEL_NAME,
    input="입사 8개월 됐고 연차를 2일 썼어. 남은 연차를 계산 과정과 함께 알려줘.",
    reasoning={"effort": "medium"},
    max_output_tokens=60,
)

print(repr(r.output_text))
print(r.status, r.incomplete_details.reason if r.incomplete_details else None)
print(r.usage.output_tokens, r.usage.output_tokens_details.reasoning_tokens)

# 고민을 하다가 max토큰으로 설정한 60토큰이 넘어버려서 아무런 답변이 안나온다.