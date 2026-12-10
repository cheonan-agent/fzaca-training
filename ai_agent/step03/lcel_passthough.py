# step03/lcel_passthrough.py — 7장: 값을 넘기고(Passthrough), 덧붙이고(assign), 나란히 돌리기(Parallel)
from operator import itemgetter

from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough

# 실습용 가짜 검색기: 질문에 "출장"이 있으면 출장 조항, 아니면 근무 조항
fake_search = RunnableLambda(lambda q: ["제40조", "제42조"] if "출장" in q else ["제10조"])

# ① RunnablePassthrough — 받은 값을 그대로 넘긴다
print("①", RunnablePassthrough().invoke({"question": "출장비 정산"}))

# ② itemgetter — 딕셔너리에서 값 하나를 꺼낸다
print("②", (itemgetter("question") | fake_search).invoke({"question": "출장비 정산"}))

# ③ assign — 받은 딕셔너리는 그대로 두고 키를 하나 덧붙인다
add_docs = RunnablePassthrough.assign(docs=itemgetter("question") | fake_search)
print("③", add_docs.invoke({"question": "출장비 정산"}))

# ④ RunnableParallel — 같은 입력으로 여러 일을 나란히 하고 결과를 딕셔너리로 모은다
both = RunnableParallel(question=RunnablePassthrough(), docs=fake_search, length=RunnableLambda(len))
print("④", both.invoke("근무 시간"))