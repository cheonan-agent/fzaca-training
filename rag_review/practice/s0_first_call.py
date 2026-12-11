import argparse
import logging

from rag.config import setup_logging
from rag.llm import get_answer_model, get_llm

logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    """CLI 실행 인자를 파싱한다.

    Args:
        없음

    Returns:
        argparse.Namespace: 파싱된 인자 객체 (--dev 포함).
    """
    parser = argparse.ArgumentParser(
        description="0단계: ChatOpenAI 기본 호출 및 구조화 출력(FaqAnswer) 확인 스크립트"
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="DEBUG 레벨 이상의 상세 로그를 CLI에 출력합니다.",
    )
    return parser.parse_args()


def run_first_calls() -> None:
    """get_llm()과 get_answer_model()을 각각 1회 호출하고 결과의 타입과 값을 출력한다.

    Args:
        없음

    Returns:
        None
    """
    logger.debug("run_first_calls() 진입")

    # 1. 기본 ChatOpenAI 호출
    logger.info("1단계: get_llm() 모델 호출 시작")
    try:
        llm = get_llm()
        prompt = "에이랩 IT 헬프데스크 챗봇 테스트입니다. 한 문장으로 인사해 주세요."
        logger.debug("기본 LLM 요청 프롬프트: %s", prompt)
        raw_response = llm.invoke(prompt)
    except Exception:
        logger.exception("get_llm() 호출 실패")
        raise

    logger.info("1단계: get_llm() 모델 호출 완료")
    print("\n=== 1. get_llm() 호출 결과 ===")
    print(f"타입: {type(raw_response)}")
    print(f"값 (content): {raw_response.content}")

    # 2. 구조화 출력 모델(FaqAnswer) 호출
    logger.info("2단계: get_answer_model() 모델 호출 시작")
    try:
        answer_model = get_answer_model()
        structured_prompt = (
            "사내 Wi-Fi 연결이 안 될 때 먼저 확인할 점을 간단히 안내해 주세요. "
            "참고 문서가 주어지지 않았으므로 sources는 빈 리스트로 반환하세요."
        )
        logger.debug("구조화 모델 요청 프롬프트: %s", structured_prompt)
        structured_response = answer_model.invoke(structured_prompt)
    except Exception:
        logger.exception("get_answer_model() 호출 실패")
        raise

    logger.info("2단계: get_answer_model() 모델 호출 완료")
    print("\n=== 2. get_answer_model() 호출 결과 ===")
    print(f"타입: {type(structured_response)}")
    print(f"값: {structured_response}")

    logger.debug("run_first_calls() 종료")


def main() -> None:
    """스크립트 진입점. 로깅을 초기화한 뒤 LLM 첫 호출 확인을 실행한다.

    Args:
        없음

    Returns:
        None
    """
    args = parse_args()
    setup_logging(dev=args.dev)

    logger.info("0단계 첫 호출 확인 시작 (dev=%s)", args.dev)
    try:
        run_first_calls()
    except Exception:
        logger.error("0단계 첫 호출 확인 중 오류가 발생했습니다.")
        raise
    logger.info("0단계 첫 호출 확인 완료")


if __name__ == "__main__":
    main()
