# step02/repeat_test.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()
QUESTION = "신입사원에게 연차 사용 팁을 한 문장으로 알려줘."

for i in range(5):
    r = client.responses.create(
        model=MODEL_NAME,
        input=QUESTION,
        reasoning={"effort": 'low'},
    )
    print(f"{i + 1}. {r.output_text}")