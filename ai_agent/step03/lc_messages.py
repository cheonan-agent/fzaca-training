# step03/lc_messages.py — 1장: STEP 02와 같은 메시지 목록을 그대로 보낸다
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

from app.config import SYSTEM_PROMPT

load_dotenv()

llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})

messages = [
    {"role": "system", "content": SYSTEM_PROMPT},
    {"role": "user", "content": "점심시간은 몇 시부터야?"},
]
print(llm.invoke(messages).text)