# step01/chapter17.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()                         # app.config가 load_dotenv()로 읽어 둔 OPENAI_API_KEY를 쓴다

response = client.chat.completions.create(
    model=MODEL_NAME,
    messages=[
        {"role": "system", "content": "너는 초등학생에게 설명하는 선생님이다"},
        {"role": "user", "content": "연차를 신청할 때 주의할 점을 한 문장으로 알려줘."},
    ],
    reasoning_effort=REASONING_EFFORT,
)

print(response.choices[0].message.content)
print(response.usage.prompt_tokens, response.usage.completion_tokens, response.usage.total_tokens)
print(response.choices[0].finish_reason)
# print(response)