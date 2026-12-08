# step03/qdrant_basic.py — 5장: 같은 일을 Qdrant로 (로컬 폴더 모드, 서버 없이)
import uuid

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)
chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))

# Qdrant의 id는 숫자나 UUID만 된다 → 조항 번호로 UUID를 만든다 (같은 조항이면 늘 같은 UUID)
ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, c.metadata["article"])) for c in chunks]

store = QdrantVectorStore.from_documents(
    chunks,
    embeddings,
    path="data/practice_qdrant",  # 폴더에 저장 (실무에서는 url="http://서버주소:6333")
    collection_name="practice",
    ids=ids,  # 같은 id면 덮어쓴다 → 여러 번 실행해도 62개
)
print("저장된 개수:", store.client.count("practice").count)

# 검색하는 코드는 Chroma와 똑같다 — 점수는 '유사도'라서 클수록 가깝다
for doc, score in store.similarity_search_with_score("USB 써도 돼?", k=3):
    print(f"{score:.3f}  {doc.metadata['article']} ({doc.metadata['title']})")

store.client.close()  # 다 쓴 뒤 직접 닫는다 (안 닫으면 Windows에서 종료할 때 오류 메시지가 뜬다)