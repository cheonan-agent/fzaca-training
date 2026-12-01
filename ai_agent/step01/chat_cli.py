# step01/chat_cli.py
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

    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=conv.messages,
        reasoning_effort=REASONING_EFFORT,
        max_completion_tokens=20,
    )
    choice = response.choices[0]
    reply = choice.message.content or "(빈 답변)"
    if choice.finish_reason == "length":
        reply += " (답변이 짤렸습니다)"

    conv.add("assistant", reply)
    print(f"🤖 {reply}")

print(f"대화 메시지 {len(conv)}개")