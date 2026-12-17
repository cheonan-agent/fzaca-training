# step04/rerank_compare.py — 6장: 두 리랭커의 순위·점수·시간 비교 (리랭커는 내 PC에서 돈다)
import time

from app.rag.hybrid import build_hybrid_retriever
from app.rag.rerank import get_cross_encoder, get_flashrank, rerank
from app.rag.store import get_vectorstore

question = "비밀번호는 며칠마다 바꿔야 해?"  # 정답: 제43조 (제42조 정산 기한과 헷갈리기 쉽다)
candidates = build_hybrid_retriever(get_vectorstore(), k=12).invoke(question)
print("후보 12개 (하이브리드 순서):", [d.metadata["article"] for d in candidates])

for name, load in [("flashrank", get_flashrank), ("cross-encoder", get_cross_encoder)]:
    start = time.perf_counter()
    load()  # 모델 불러오기 (처음 한 번만 오래 걸린다)
    loaded = time.perf_counter()
    top = rerank(question, candidates, top_n=4, name=name)
    done = time.perf_counter()
    print(f"\n[{name}] 모델 준비 {loaded - start:.1f}초 · 다시 줄 세우기 {done - loaded:.2f}초")
    for d in top:
        print(f"  {d.metadata['rerank_score']:>8.4f}  {d.metadata['article']} ({d.metadata['title']})")