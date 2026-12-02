# 확장 — step02/chat_cli.py
from openai import OpenAI

from app.config import MODEL_NAME, REASONING_EFFORT, SYSTEM_PROMPT
from app.conversation import Conversation, ConversationError

client = OpenAI()
conv = Conversation("cli", system_prompt=SYSTEM_PROMPT)
print("사내 규정 도우미입니다. '종료'를 입력하면 끝납니다.")

while True:
    user_input = input("👤 ")
    if user_input.strip() == "종료":
        break
    try:
        conv.add("user", user_input)
    except ConversationError as e:
        print(f"🤖 {e}")
        continue

    response = client.responses.create(
        model=MODEL_NAME,
        input=conv.messages,
        reasoning={"effort": REASONING_EFFORT},
        max_output_tokens=20,
    )
    reply = response.output_text or "(빈 답변)"
    if response.status == "incomplete":
        reply += " (답변이 잘렸습니다)"

    conv.add("assistant", reply)
    print(f"🤖 {reply}")