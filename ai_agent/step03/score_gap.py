# 도전 — step03/score_gap.py: 1·2위 점수 차이로 "몰려 있음"을 알아내기
from app.rag.store import get_vectorstore

store = get_vectorstore()

question = input("질문: ") or "며칠 안에 내야 해?"
results = store.similarity_search_with_score(question, k=4)
for doc, score in results:
    print(f"{score:.3f}  {doc.metadata['article']} ({doc.metadata['title']})")

gap = results[1][1] - results[0][1]  # 1위와 2위의 거리 차이 (Chroma는 작을수록 가깝다)
if gap < 0.05:
    print(f"1·2위 차이 {gap:.3f} — 점수가 몰려 있다. 어느 쪽을 묻는지 되묻는다.")