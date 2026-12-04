# step03/lc_first_call.py — 1장: ChatOpenAI로 첫 호출
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

load_dotenv()

llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})

response = llm.invoke("에이랩 같은 회사의 사내 규정 도우미가 하는 일을 한 문장으로 말해 줘.")

print("① 응답 종류:", type(response).__name__)
print("② content:", response.content)      # Responses API에서는 블록 목록이다
print("③ text:", response.text)            # 글자만 꺼낼 때는 .text를 쓴다
print("④ 사용량:", response.usage_metadata)