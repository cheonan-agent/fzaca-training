# step02/parse_demo.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT, SYSTEM_PROMPT
from app.schemas import ChatAnswer

client = OpenAI()

a_list = ["회사 근처 맛집 추천해 줘", "점심시간은 몇 시부터야?", "How many vacation days do I get?"]
for i in a_list:
    response = client.responses.parse(
        model=MODEL_NAME,
        instructions=SYSTEM_PROMPT,
        input=i,
        text_format=ChatAnswer,
        reasoning={"effort": REASONING_EFFORT},
    )
    print(response.output_parsed)

"""
#원래코드
response = client.responses.parse(
    model=MODEL_NAME,
    instructions=SYSTEM_PROMPT,
    input="USB에 회사 자료 옮겨도 돼?",
    text_format=ChatAnswer,
    reasoning={"effort": REASONING_EFFORT},
)

answer = response.output_parsed
print(type(answer).__name__)
print(answer.answer)
print(answer.category, answer.found_in_rules, answer.sources)
print(response.output_text)
"""
