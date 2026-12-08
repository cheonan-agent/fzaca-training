# step03/rank_articles.py — 4장: 질문과 62개 조항의 유사도 순위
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
doc_vectors = embeddings.embed_documents([c.page_content for c in chunks])  # 62개를 한 번에

question = input("질문: ") or "출장 다녀오면 보고서는 언제까지 내야 해?"
print("사용한 질문:", question)
q_vec = embeddings.embed_query(question)

scores = sorted(
    ((cosine(q_vec, v), c.metadata["article"], c.metadata["title"]) for v, c in zip(doc_vectors, chunks)),
    reverse=True,
)
for score, article, title in scores[:5]:
    print(f"{score:.3f}  {article} ({title})")