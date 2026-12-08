# 확장 — step03/rank_styles.py
import math

from dotenv import load_dotenv
from langchain_openai import OpenAIEmbeddings

from app.rag.loader import load_document
from app.rag.splitter import split_by_article

load_dotenv()
embeddings = OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


chunks = split_by_article(load_document("data/docs/alab_rules.pdf"))
doc_vectors = embeddings.embed_documents([c.page_content for c in chunks])  # 조항은 한 번만 임베딩

questions = [
    "출장 보고서의 제출 기한을 알려 주십시오.",
    "출장 갔다 왔는데 보고서 언제까지 내?",
    "보고서 마감",
]
for q in questions:
    q_vec = embeddings.embed_query(q)
    scores = sorted(((cosine(q_vec, v), c.metadata["article"]) for v, c in zip(doc_vectors, chunks)), reverse=True)
    print(q)
    print("  " + ", ".join(f"{article}({score:.3f})" for score, article in scores[:5]))