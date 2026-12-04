# step03/lc_structured.py — 1장: 구조화 출력 (STEP 02의 responses.parse와 같은 일)
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from app.config import SYSTEM_PROMPT
from app.schemas import ChatAnswer

load_dotenv()

llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})
messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": "노트북을 집에 가져가도 돼?"},
]

# ① ChatAnswer 객체로 바로 받기
answer = llm.with_structured_output(ChatAnswer).invoke(messages)
print("① 객체:", answer)
print("   분류:", answer.category, "/ 근거 찾음:", answer.found_in_rules)

# ② include_raw=True — 원래 응답(토큰 사용량)까지 함께 받기
result = llm.with_structured_output(ChatAnswer, include_raw=True).invoke(messages)
print("② 키:", list(result.keys()))
print("   parsed:", result["parsed"])
print("   사용량:", result["raw"].usage_metadata)