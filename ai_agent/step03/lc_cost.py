# 확장 — step03/lc_cost.py
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from app.config import SYSTEM_PROMPT
from app.schemas import ChatAnswer

load_dotenv()

PRICE_PER_1M = {"input": 0.10, "cached_input": 0.01, "output": 0.50}  # gpt-6-luna, 달러 (STEP 02 1장)


def cost_usd(input_tokens: int, cached_tokens: int, output_tokens: int) -> float:
    fresh = input_tokens - cached_tokens
    return (
        fresh * PRICE_PER_1M["input"]
        + cached_tokens * PRICE_PER_1M["cached_input"]
        + output_tokens * PRICE_PER_1M["output"]
    ) / 1_000_000


llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})
model = llm.with_structured_output(ChatAnswer, include_raw=True)

messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": "노트북을 집에 가져가도 돼?"},
]
result = model.invoke(messages)

meta = result["raw"].usage_metadata
input_tokens = meta["input_tokens"]
cached = meta.get("input_token_details", {}).get("cache_read", 0)
output_tokens = meta["output_tokens"]

print("답변:", result["parsed"].answer)
print(f"입력 {input_tokens} (캐시 {cached}) / 출력 {output_tokens} 토큰")
print(f"비용: ${cost_usd(input_tokens, cached, output_tokens):.7f}")