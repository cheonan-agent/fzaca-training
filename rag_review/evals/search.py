"""RAG 최적화 기법: 하이브리드 검색(BM25), 질문 다시 쓰기(Multi-Query), 리랭커."""

import logging
import re
import time
from dataclasses import dataclass

from kiwipiepy import Kiwi
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from pydantic import BaseModel, Field
from rank_bm25 import BM25Okapi

from evals.settings import CROSS_ENCODER_MODEL, FETCH_K, N_QUERIES
from rag.llm import get_llm
from rag.store import get_embeddings

logger = logging.getLogger(__name__)

# 뜻이 있는 말만 남긴다: 명사, 대명사, 동사, 형용사, 어근, 영어, 숫자
_KEEP_TAGS = ("NN", "NP", "VV", "VA", "XR", "SL", "SN")

# 예시는 평가셋과 겹치지 않는 FAQ로만 적는다 (정답을 미리 알려 주지 않기 위해).
_MULTI_QUERY_PROMPT = """너는 회사 IT 헬프데스크 FAQ 검색을 돕는 도우미다.
직원의 질문을 FAQ에서 찾기 좋은 검색 문장 {n}개로 바꿔라.

규칙:
- 일상어, 줄임말, 상품 이름을 FAQ에서 쓸 만한 공식 용어로 바꾼다. 예: 프린트가 먹통 → 프린터 인쇄 오류, 와파 → 사내 와이파이 연결
- 질문이 여러 가지를 함께 물으면 하나씩 나눠 쓴다.
- 질문에 없는 조건이나 숫자를 지어내지 않는다. 질문에 답하지 않는다."""


@dataclass(frozen=True)
class SearchConfig:
    """비교할 검색 설정 하나.

    Attributes:
        name (str): 비교표에 표시할 이름.
        k (int): LLM에 넘길 FAQ 개수.
        multi_query (bool): 질문 다시 쓰기 사용 여부.
        hybrid (bool): BM25 키워드 검색을 함께 쓸지 여부.
        rerank (bool): 교차 인코더로 순위를 다시 매길지 여부.
    """

    name: str
    k: int = 3
    multi_query: bool = False
    hybrid: bool = False
    rerank: bool = False


class SearchQueries(BaseModel):
    """질문 하나를 바꿔 쓴 검색 문장 목록.

    Attributes:
        queries (list[str]): 검색 문장 목록.
    """

    queries: list[str] = Field(description="FAQ 검색 문장 목록")


def faq_id(doc: Document) -> str:
    """Document에서 FAQ 번호를 꺼낸다.

    Args:
        doc (Document): FAQ 청크.

    Returns:
        str: FAQ 번호 (예: 'FAQ-201').
    """
    return str(doc.metadata["faq_id"])


def rewrite_question(question: str) -> list[str]:
    """질문을 여러 검색 문장으로 바꾸고 원래 질문을 맨 앞에 둔다.

    Args:
        question (str): 사용자 질문.

    Returns:
        list[str]: [원래 질문, 검색 문장 1, ...].
    """
    model = get_llm().with_structured_output(SearchQueries)
    result = model.invoke(
        [("system", _MULTI_QUERY_PROMPT.format(n=N_QUERIES)), ("user", question)]
    )
    queries = [question, *[q for q in result.queries if q.strip()][:N_QUERIES]]
    logger.debug("rewrite_question() 종료 (queries=%s)", queries)
    return queries


def merge_by_rank(rankings: list[list[Document]], c: int = 60) -> list[Document]:
    """여러 검색 결과를 순위로 합친다 (RRF, 점수 = 합계 1 / (c + 순위)).

    Args:
        rankings (list[list[Document]]): 검색 결과 목록들.
        c (int): 순위 차이를 완만하게 만드는 상수.

    Returns:
        list[Document]: 점수가 높은 순으로 정렬한 중복 없는 FAQ 목록.
    """
    scores: dict[str, float] = {}
    docs: dict[str, Document] = {}
    for ranking in rankings:
        for rank, doc in enumerate(ranking, start=1):
            key = faq_id(doc)
            scores[key] = scores.get(key, 0.0) + 1 / (c + rank)
            docs[key] = doc
    return [docs[key] for key in sorted(scores, key=lambda key: scores[key], reverse=True)]


class KeywordSearch:
    """Kiwi로 낱말을 자르고 BM25로 점수를 매기는 키워드 검색기."""

    def __init__(self, chunks: list[Document]) -> None:
        """FAQ 청크로 BM25 색인을 만든다.

        Args:
            chunks (list[Document]): FAQ 청크 목록.

        Returns:
            None
        """
        self._chunks = chunks
        self._kiwi = Kiwi()
        self._bm25 = BM25Okapi([self._tokenize(c.page_content) for c in chunks])

    def _tokenize(self, text: str) -> list[str]:
        """문장에서 뜻이 있는 낱말만 소문자로 뽑는다.

        Args:
            text (str): 원문.

        Returns:
            list[str]: 낱말 목록.
        """
        tokens = self._kiwi.tokenize(re.sub(r"\s+", " ", text))
        return [t.form.lower() for t in tokens if t.tag.startswith(_KEEP_TAGS)]

    def search(self, query: str, k: int) -> list[Document]:
        """키워드가 겹치는 FAQ를 점수 순으로 찾는다.

        Args:
            query (str): 검색 문장.
            k (int): 최대 개수.

        Returns:
            list[Document]: 겹치는 낱말이 있는 FAQ 목록.
        """
        scores = self._bm25.get_scores(self._tokenize(query))
        order = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:k]
        return [self._chunks[i] for i in order if scores[i] > 0]


class Reranker:
    """교차 인코더로 (질문, FAQ) 쌍의 관련성을 직접 매기는 리랭커."""

    def __init__(self) -> None:
        """교차 인코더 모델을 불러온다.

        Args:
            없음

        Returns:
            None
        """
        from sentence_transformers import CrossEncoder  # 무거워서 쓸 때만 불러온다

        self._model = CrossEncoder(CROSS_ENCODER_MODEL)
        self._cache: dict[tuple[str, str], float] = {}
        self.seconds: list[float] = []  # 후보 FETCH_K개를 새로 채점하는 데 걸린 시간

    def rerank(self, question: str, docs: list[Document]) -> list[Document]:
        """후보 FAQ를 질문과의 관련성 순으로 다시 세운다. 같은 쌍은 다시 채점하지 않는다.

        Args:
            question (str): 사용자의 원래 질문.
            docs (list[Document]): 후보 FAQ 목록.

        Returns:
            list[Document]: 관련성이 높은 순으로 정렬한 FAQ 목록.
        """
        new_docs = [d for d in docs if (question, faq_id(d)) not in self._cache]
        if new_docs:
            start = time.perf_counter()
            scores = self._model.predict([(question, d.page_content) for d in new_docs])
            if len(new_docs) == FETCH_K:
                self.seconds.append(time.perf_counter() - start)
            for doc, score in zip(new_docs, scores, strict=True):
                self._cache[(question, faq_id(doc))] = float(score)
        return sorted(docs, key=lambda d: self._cache[(question, faq_id(d))], reverse=True)


class Searcher:
    """설정에 따라 기법을 켜고 끄며 FAQ를 찾는 검색기."""

    def __init__(self, chunks: list[Document]) -> None:
        """평가용 벡터 DB(메모리)와 키워드 색인, 리랭커를 준비한다.

        챗봇이 쓰는 data/qdrant는 열지 않으므로 서버를 켜 둔 채로도 실행할 수 있다.

        Args:
            chunks (list[Document]): FAQ 청크 목록.

        Returns:
            None
        """
        self._embeddings = get_embeddings()
        self._store = QdrantVectorStore.from_documents(
            chunks, self._embeddings, location=":memory:", collection_name="eval"
        )
        self._keyword = KeywordSearch(chunks)
        self.reranker = Reranker()
        self._vectors: dict[str, list[float]] = {}
        logger.info("평가용 검색기 준비 완료 (chunks=%d)", len(chunks))

    def embed(self, queries: list[str]) -> None:
        """검색 문장을 한 번에 임베딩해 기억해 둔다.

        Args:
            queries (list[str]): 검색 문장 목록.

        Returns:
            None
        """
        new = [q for q in dict.fromkeys(queries) if q not in self._vectors]
        if new:
            self._vectors.update(zip(new, self._embeddings.embed_documents(new), strict=True))

    def search(self, queries: list[str], config: SearchConfig) -> list[Document]:
        """설정에 맞는 기법으로 FAQ를 찾는다.

        Args:
            queries (list[str]): [원래 질문, 바꿔 쓴 문장, ...]. multi_query가 꺼져 있으면 원래 질문만 쓴다.
            config (SearchConfig): 검색 설정.

        Returns:
            list[Document]: 상위 config.k개 FAQ.
        """
        question = queries[0]
        used = queries if config.multi_query else [question]
        self.embed(used)

        rankings = [
            self._store.similarity_search_by_vector(self._vectors[q], k=FETCH_K) for q in used
        ]
        if config.hybrid:
            rankings += [self._keyword.search(q, k=FETCH_K) for q in used]
        docs = merge_by_rank(rankings) if len(rankings) > 1 else rankings[0]

        if config.rerank:
            docs = self.reranker.rerank(question, docs[:FETCH_K])
        found = docs[: config.k]
        logger.debug("search() 종료 (config=%s, found=%s)", config.name, [faq_id(d) for d in found])
        return found
