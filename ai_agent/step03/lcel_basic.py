# step03/lcel_basic.py — 7장: 프롬프트 | 모델 | 파서
from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

load_dotenv()

prompt = ChatPromptTemplate.from_messages([
    ("system", "너는 사내 규정 도우미다. 한 문장으로 답한다."),
    ("user", "{question}"),
])
print(f"prompt 변수: {prompt}\n")
llm = ChatOpenAI(model="gpt-6-luna", use_responses_api=True, reasoning={"effort": "none"})
print(f"llm 변수: {llm}\n")
chain = prompt | llm | StrOutputParser()  # 앞 단계의 출력이 다음 단계의 입력이 된다
print(f"chain 변수: {chain}, \n\nchain type: {type(chain)}")

# ① invoke — 하나 넣고 하나 받기
print(chain.invoke({"question": "반차가 뭐야?"}))

# ② batch — 여러 개를 한 번에 (동시에 보낸다)
# 기본 — step03/lcel_basic.py ② 부분
for answer in chain.batch([
    {"question": "병가가 뭐야?"},
    {"question": "공가가 뭐야?"},
    {"question": "경조 휴가가 뭐야?"},
    {"question": "재택 근무가 뭐야?"},
]):
    print("-", answer)

# ③ stream — 만들어지는 대로 조금씩 받기
for piece in chain.stream({"question": "리프레시 휴가가 뭐야?"}):
    print(piece, end="", flush=True)
print()