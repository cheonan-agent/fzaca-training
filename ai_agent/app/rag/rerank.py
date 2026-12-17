# app/rag/rerank.py
import asyncio
from functools import lru_cache

from langchain_core.documents import Document

from app.config import CROSS_ENCODER_MODEL, FLASHRANK_MODEL, MODEL_DIR


@lru_cache
def get_cross_encoder():
    from sentence_transformers import CrossEncoder  # 무거운 패키지라 쓸 때만 불러온다

    return CrossEncoder(CROSS_ENCODER_MODEL)


@lru_cache
def get_flashrank():
    from flashrank import Ranker

    return Ranker(model_name=FLASHRANK_MODEL, cache_dir=MODEL_DIR)


def score_pairs(question: str, docs: list[Document], name: str) -> list[float]:
    """(질문, 조항) 쌍마다 관련성 점수를 매긴다. 클수록 관련이 깊다."""
    if name == "cross-encoder":
        scores = get_cross_encoder().predict([(question, d.page_content) for d in docs])
        return [float(s) for s in scores]
    if name == "flashrank":
        from flashrank import RerankRequest

        passages = [{"id": i, "text": d.page_content} for i, d in enumerate(docs)]
        results = get_flashrank().rerank(RerankRequest(query=question, passages=passages))
        scores = [0.0] * len(docs)
        for r in results:  # 결과는 점수 순으로 섞여 나오므로 id로 제자리를 찾는다
            scores[r["id"]] = float(r["score"])
        return scores
    raise ValueError(f"모르는 리랭커다: {name}")


def rerank(question: str, docs: list[Document], top_n: int, name: str) -> list[Document]:
    """후보 조항을 점수 순으로 다시 세우고 top_n개만 남긴다. 점수는 메타데이터에 적어 둔다."""
    if not docs:
        return []
    scores = score_pairs(question, docs, name)
    order = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)[:top_n]
    return [
        Document(page_content=docs[i].page_content, metadata={**docs[i].metadata, "rerank_score": round(scores[i], 4)})
        for i in order
    ]


async def arerank(question: str, docs: list[Document], top_n: int, name: str) -> list[Document]:
    """리랭커는 CPU를 오래 쓰므로 별도 스레드에서 돌려 서버가 멈추지 않게 한다."""
    return await asyncio.to_thread(rerank, question, docs, top_n, name)