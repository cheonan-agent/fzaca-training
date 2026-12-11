import logging
import os
import sys

from dotenv import load_dotenv

load_dotenv()

MODEL_NAME: str = os.getenv("MODEL_NAME", "gpt-6-luna")
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
FAQ_PATH: str = os.getenv("FAQ_PATH", "data/helpdesk_faq.md")
QDRANT_PATH: str = os.getenv("QDRANT_PATH", "data/qdrant")
COLLECTION: str = os.getenv("COLLECTION", "helpdesk_faq")
TOP_K: int = int(os.getenv("TOP_K", "3"))

logger = logging.getLogger(__name__)


def setup_logging(dev: bool = False) -> None:
    """애플리케이션 전체의 로깅 수준과 출력 형식을 설정한다.

    향후 CLI 출력과 파일 로그를 분리할 수 있도록 독립적인 함수로 관리한다.

    Args:
        dev (bool): True이면 DEBUG 이상, False이면 INFO 이상 로그를 출력한다.

    Returns:
        None
    """
    level = logging.DEBUG if dev else logging.INFO
    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    cli_handler = logging.StreamHandler(sys.stdout)
    cli_handler.setLevel(level)
    cli_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()
    root_logger.addHandler(cli_handler)

    logger.debug(
        "로깅 설정 완료 (level=%s, MODEL_NAME=%s, EMBEDDING_MODEL=%s, "
        "FAQ_PATH=%s, QDRANT_PATH=%s, COLLECTION=%s, TOP_K=%d)",
        logging.getLevelName(level),
        MODEL_NAME,
        EMBEDDING_MODEL,
        FAQ_PATH,
        QDRANT_PATH,
        COLLECTION,
        TOP_K,
    )
