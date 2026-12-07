# step03/lc_prompt2.py
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

load_dotenv()

prompt = ChatPromptTemplate.from_messages([
    ("system", "너는 {company}의 사내 규정 도우미다. {style}으로 답한다. 질문한 사람은 {years}년 차 직원이다."),
    ("user", "{question}"),
])

print(prompt.input_variables)

# ① 템플릿에 값을 채우면 메시지 목록이 된다
filled = prompt.invoke({
    "company": "에이랩 주식회사", 
    "style": "존댓말 한 문장",
    "years": 1,
    "question": "연차는 뭐야?"
    })
for m in filled.to_messages():
    print(f"[{m.type}] {m.content}")

# ② 채운 메시지를 그대로 모델에 보낸다
llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})
print("\n답변:", llm.invoke(filled).text)