# app/rag/store.py
import logging
from pathlib import Path

from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

from app.config import CHUNK_HEADER, EMBEDDING_MODEL, RULES_PATH, VECTORDB_DIR
from app.rag.loader import load_document
from app.rag.splitter import add_chapter_header, split_by_article

logger = logging.getLogger(__name__)

COLLECTION = "alab_rules"


def get_embeddings() -> OpenAIEmbeddings:
    # 조항이 짧아 길이 검사가 필요 없다 → 끄면 tiktoken 파일을 내려받지 않아도 된다 (STEP 02 3장 참고)
    return OpenAIEmbeddings(model=EMBEDDING_MODEL, check_embedding_ctx_length=False)


def build_vectorstore(path: str = RULES_PATH) -> Chroma:
    """규정 문서를 읽고 → 조항으로 자르고 → 임베딩해서 Chroma에 저장한다."""
    chunks = split_by_article(load_document(path))
    if CHUNK_HEADER == "chapter":  # STEP 04: 조항 앞에 장 이름을 붙여 저장한다 (3장)
        chunks = add_chapter_header(chunks)
    store = Chroma.from_documents(
        chunks,
        get_embeddings(),
        collection_name=COLLECTION,
        persist_directory=VECTORDB_DIR,
        ids=[c.metadata["article"] for c in chunks],  # 조항 번호를 id로 → 다시 만들어도 중복되지 않는다
    )
    logger.info("벡터 DB 생성: %s, 청크 %d개", path, len(chunks))
    return store


def get_vectorstore() -> Chroma:
    """저장된 벡터 DB가 있으면 열고, 없으면 새로 만든다."""
    if Path(VECTORDB_DIR).exists():
        store = Chroma(collection_name=COLLECTION, embedding_function=get_embeddings(), persist_directory=VECTORDB_DIR)
        if store._collection.count() > 0:
            return store
    return build_vectorstore()