# step03/chroma_reopen.py — 5장: 저장해 둔 DB 다시 열기 + 메타데이터 필터
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)

# 다시 임베딩하지 않고 폴더에서 연다 (비용이 들지 않는다)
store = Chroma(collection_name="practice", embedding_function=embeddings, persist_directory="data/practice_chroma")
print("열린 개수:", store._collection.count())

question = "며칠 안에 내야 해?"
print("\n① 전체에서 검색")
for doc in store.similarity_search(question, k=3):
    print(" ", doc.metadata["article"], doc.metadata["title"], "|", doc.metadata["chapter"])

print("\n② 제5장 안에서만 검색 (filter)")
for doc in store.similarity_search(question, k=3, filter={"chapter": "제5장 출장과 비용"}):
    print(" ", doc.metadata["article"], doc.metadata["title"], "|", doc.metadata["chapter"])

print("\n③ retriever로 바꾸기 — 질문 하나를 넣으면 문서 목록이 나오는 부품")
retriever = store.as_retriever(search_kwargs={"k": 2})
print(" ", [d.metadata["article"] for d in retriever.invoke("비밀번호 변경 주기")])

print("\n③ retriever로 바꾸기 — 질문 하나를 넣으면 문서 목록이 나오는 부품2")
retriever = store.as_retriever(search_kwargs={"k": 2})
print(" ", [d.page_content for d in retriever.invoke("비밀번호 변경 주기")])

# 확장 — step03/chroma_reopen.py 맨 아래에 추가
print("\n④ 제6장 안에서만 검색 (filter)")
for doc in store.similarity_search("며칠마다 해야 해?", k=3, filter={"chapter": "제6장 보안"}):
    print(" ", doc.metadata["article"], doc.metadata["title"], "|", doc.metadata["chapter"])