# step02/temperature_test.py
import openai
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()

try:
    r = client.responses.create(
        model=MODEL_NAME,
        input="신입사원에게 연차 사용 팁을 한 문장으로 알려줘.",
        reasoning={"effort": REASONING_EFFORT},
        temperature=0,
    )
    print("지원함:", r.output_text)
except openai.BadRequestError as e:
    print("지원하지 않음:", e.message)