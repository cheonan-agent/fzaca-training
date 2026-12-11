import argparse
import logging

from rag.config import TOP_K, setup_logging
from rag.llm import FaqAnswer, get_answer_model
from rag.store import get_vectorstore

logger = logging.getLogger(__name__)

SYSTEM_PROMPT_TEMPLATE = """당신은 에이랩 주식회사 IT 헬프데스크 챗봇입니다.
아래 [FAQ]에 있는 내용만 근거로 사용자 질문에 답하세요.

규칙:
1. 반드시 [FAQ] 내용만 근거로 짧고 명확하게 답합니다. 추측하거나 외부 지식을 덧붙이지 마세요.
2. 답변 작성에 실제로 사용한 FAQ 번호(예: FAQ-201)를 sources 필드에 적습니다.
3. [FAQ]에 질문에 대한 답이 없으면 반드시 "FAQ에서 찾을 수 없습니다. 헬프데스크(내선 2580)로 문의해 주세요."라고 답하고 sources는 빈 리스트([])로 비웁니다.

[FAQ]
{faq_context}"""


def parse_args() -> argparse.Namespace:
    """CLI 실행 인자를 파싱한다.

    Args:
        없음

    Returns:
        argparse.Namespace: 파싱된 인자 객체 (--dev 포함).
    """
    parser = argparse.ArgumentParser(
        description="3단계: LCEL 없이 직접 작성한 RAG 질의응답 확인 스크립트"
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="DEBUG 레벨 이상의 상세 로그를 CLI에 출력합니다.",
    )
    return parser.parse_args()


def ask(
    question: str,
    k: int = TOP_K,
    show_prompt: bool = False,
) -> tuple[list[str], FaqAnswer]:
    """벡터 검색, 프롬프트 조립, LLM 호출을 순차적으로 수행해 FAQ 답변을 반환한다.

    Args:
        question (str): 사용자 질문 문자열.
        k (int): 벡터 DB에서 검색할 FAQ 개수. 기본값은 설정의 TOP_K(3).
        show_prompt (bool): True이면 조립된 시스템 프롬프트 전체를 출력한다.

    Returns:
        tuple[list[str], FaqAnswer]: (검색된 faq_id 목록, 구조화된 FaqAnswer 객체).
    """
    logger.debug("ask() 진입 (question=%s, k=%d, show_prompt=%s)", question, k, show_prompt)

    # 1. 벡터 DB에서 관련 FAQ 검색
    store = get_vectorstore()
    try:
        docs = store.similarity_search(question, k=k)
    finally:
        store.client.close()
        logger.debug("Qdrant 클라이언트 연결 종료 완료")

    retrieved_faq_ids = [str(doc.metadata.get("faq_id", "-")) for doc in docs]
    logger.info("FAQ 검색 완료 (retrieved=%s)", retrieved_faq_ids)

    # 2. 검색된 FAQ 본문을 빈 줄로 이어 시스템 프롬프트 조립
    faq_context = "\n\n".join(doc.page_content for doc in docs)
    system_prompt = SYSTEM_PROMPT_TEMPLATE.format(faq_context=faq_context)

    if show_prompt:
        print("\n--- [조립된 시스템 프롬프트] ---")
        print(system_prompt)
        print("--- [시스템 프롬프트 끝] ---")

    # 3. 구조화 출력 모델에 system/user 메시지를 전달해 FaqAnswer 수신
    answer_model = get_answer_model()
    messages = [
        ("system", system_prompt),
        ("user", question),
    ]
    result = answer_model.invoke(messages)

    logger.info("LLM 답변 생성 완료 (sources=%s)", result.sources)
    logger.debug("ask() 종료")
    return retrieved_faq_ids, result


def main() -> None:
    """스크립트 진입점. 세 가지 대표 질문으로 직접 구현한 RAG 동작을 확인한다.

    Args:
        없음

    Returns:
        None
    """
    args = parse_args()
    setup_logging(dev=args.dev)

    questions = [
        "VPN 접속할 때 OTP가 틀렸다고 나와",
        "집에서 일하는 날 전자결재를 하려면 뭐가 필요해?",
        "법인카드 한도가 얼마야?",
    ]

    logger.info("3단계 직접 만드는 RAG 확인 시작 (dev=%s)", args.dev)
    try:
        for idx, question in enumerate(questions):
            print(f"\n==================== 질문 {idx + 1} ====================")
            print(f"질문: {question}")
            retrieved_ids, response = ask(
                question=question,
                k=TOP_K,
                show_prompt=(idx == 0),
            )
            print(f"검색된 faq_id: {retrieved_ids}")
            print(f"answer: {response.answer}")
            print(f"sources: {response.sources}")
    except Exception:
        logger.error("3단계 RAG 확인 중 오류가 발생했습니다.")
        raise

    logger.info("3단계 직접 만드는 RAG 확인 완료")


if __name__ == "__main__":
    main()
