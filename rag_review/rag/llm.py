import logging

from langchain_core.language_models import LanguageModelInput
from langchain_core.runnables import Runnable
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from rag.config import MODEL_NAME

logger = logging.getLogger(__name__)


class FaqAnswer(BaseModel):
    """IT 헬프데스크 FAQ 챗봇의 구조화된 답변 스키마.

    Attributes:
        answer (str): 사용자 질문에 대한 답변 본문.
        sources (list[str]): 답변의 근거가 된 FAQ 출처 목록.
    """

    answer: str = Field(description="사용자 질문에 대한 답변 내용")
    sources: list[str] = Field(description="답변 작성에 참고한 FAQ 출처 목록")


def get_llm() -> ChatOpenAI:
    """설정에 지정된 모델로 ChatOpenAI 인스턴스를 생성해 반환한다.

    Args:
        없음

    Returns:
        ChatOpenAI: Responses API가 활성화되고 reasoning effort가 none으로 설정된 LLM 객체.
    """
    logger.debug("get_llm() 진입 (MODEL_NAME=%s)", MODEL_NAME)
    try:
        llm = ChatOpenAI(
            model=MODEL_NAME,
            use_responses_api=True,
            reasoning={"effort": "none"},
        )
    except Exception:
        logger.exception("ChatOpenAI 인스턴스 생성 실패")
        raise

    logger.info("ChatOpenAI 인스턴스 생성 완료 (model=%s)", MODEL_NAME)
    logger.debug("get_llm() 종료 (type=%s)", type(llm).__name__)
    return llm


def get_answer_model() -> Runnable[LanguageModelInput, FaqAnswer]:
    """FaqAnswer 스키마로 구조화된 출력을 반환하는 모델을 생성한다.

    Args:
        없음

    Returns:
        Runnable[LanguageModelInput, FaqAnswer]: FaqAnswer 인스턴스를 반환하도록 바인딩된 Runnable 객체.
    """
    logger.debug("get_answer_model() 진입")
    try:
        llm = get_llm()
        structured_model = llm.with_structured_output(FaqAnswer)
    except Exception:
        logger.exception("구조화 출력 모델(FaqAnswer) 생성 실패")
        raise

    logger.info("구조화 출력 모델 생성 완료 (schema=FaqAnswer)")
    logger.debug("get_answer_model() 종료 (type=%s)", type(structured_model).__name__)
    return structured_model
