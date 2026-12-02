# step02/first_call.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()

response = client.responses.create(
    model=MODEL_NAME,
    instructions="너는 사내 규정 도우미다. 짧게 답한다.",
    input="연차를 신청할 때 주의할 점을 한 문장으로 알려줘.",
    reasoning={"effort": REASONING_EFFORT},
)

print(response.output_text)
print(response.status)
u = response.usage
print(u.input_tokens, u.output_tokens, u.output_tokens_details.reasoning_tokens, u.total_tokens)