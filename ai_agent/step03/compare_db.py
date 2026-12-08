# 도전 — step03/compare_db.py
from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)

chroma = Chroma(collection_name="practice", embedding_function=embeddings, persist_directory="data/practice_chroma")
qdrant = QdrantVectorStore.from_existing_collection(
    embedding=embeddings, collection_name="practice", path="data/practice_qdrant"
)

for question in ["USB 써도 돼?", "비밀번호 변경 주기", "출장비 정산은 언제까지?"]:
    c = chroma.similarity_search_with_score(question, k=5)
    q = qdrant.similarity_search_with_score(question, k=5)
    print(f"\n{question}")
    for (cd, cs), (qd, qs) in zip(c, q):
        same = "같음" if cd.metadata["article"] == qd.metadata["article"] else "다름"
        print(f"  Chroma {cd.metadata['article']:<5} {cs:.3f} | Qdrant {qd.metadata['article']:<5} {qs:.3f} | {same}")

qdrant.client.close()  # 5절처럼 다 쓴 Qdrant는 직접 닫는다