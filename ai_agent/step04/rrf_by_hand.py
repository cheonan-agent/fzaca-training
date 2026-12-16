# step04/rrf_by_hand.py — 4장: 두 검색 결과를 순위로 합치기 (API 없이 돈다)
from langchain_core.documents import Document

from app.rag.hybrid import rrf

# STEP 03에서 본 d13 "야근한 시간만큼 휴가로 받을 수 있어?"의 두 검색 결과 (정답: 제14조, 제34조)
vector = ["제24조", "제13조", "제33조", "제31조"]  # 벡터 검색 (STEP 03 8장 실패 사례)
keyword = ["제14조", "제11조", "제27조", "제34조"]  # 키워드 검색 (이 장의 KeywordSearch 실제 결과)


def as_docs(articles: list[str]) -> list[Document]:
    return [Document(page_content=a, metadata={"article": a}) for a in articles]


c = 60
print(f"{'조항':<6} {'벡터 순위':>8} {'키워드 순위':>10} {'RRF 점수':>10}")
scores = {}
for a in dict.fromkeys(vector + keyword):  # 순서를 지키며 중복 제거
    v = vector.index(a) + 1 if a in vector else None
    k = keyword.index(a) + 1 if a in keyword else None
    scores[a] = sum(1 / (c + r) for r in (v, k) if r)
    print(f"{a:<6} {str(v or '-'):>8} {str(k or '-'):>10} {scores[a]:>10.5f}")

merged = [d.metadata["article"] for d in rrf([as_docs(vector), as_docs(keyword)])]
print("\nrrf() 결과:", merged)