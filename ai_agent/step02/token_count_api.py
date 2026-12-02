# step02/token_count_api.py
from openai import OpenAI

from app.config import MODEL_NAME, SYSTEM_PROMPT

client = OpenAI()

result = client.responses.input_tokens.count(
    model=MODEL_NAME,
    instructions=SYSTEM_PROMPT,
    input="연차는 며칠이야?",
)
print(result.input_tokens)