import logging
import os

import httpx
import streamlit as st

from rag.config import setup_logging

if not logging.getLogger().handlers:
    setup_logging(dev=os.getenv("DEV", "").lower() == "true")

logger = logging.getLogger(__name__)

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000")


def fetch_categories() -> tuple[list[str], bool]:
    """API 서버에서 FAQ 분류 목록을 조회한다.

    Args:
        없음

    Returns:
        tuple[list[str], bool]: (분류 목록, 서버 연결 성공 여부).
    """
    try:
        response = httpx.get(f"{API_BASE_URL}/categories", timeout=5.0)
        response.raise_for_status()
        data = response.json()
        return list(data.get("categories", [])), True
    except (httpx.ConnectError, httpx.TimeoutException):
        logger.warning("API 서버 연결 실패 (GET /categories, url=%s)", API_BASE_URL)
        return [], False
    except httpx.HTTPError as exc:
        logger.warning("분류 목록 조회 실패: %s", exc)
        return [], False


def request_answer(question: str, category: str | None) -> tuple[dict | None, str | None]:
    """API 서버의 POST /ask 엔드포인트에 질문을 전송하고 응답을 받는다.

    Args:
        question (str): 사용자 질문 문자열.
        category (str | None): 선택된 분류명. 전체 검색 시 None.

    Returns:
        tuple[dict | None, str | None]: (성공 시 응답 JSON 딕셔너리, 실패 시 오류 안내 문구).
    """
    payload = {"question": question, "category": category}
    try:
        response = httpx.post(f"{API_BASE_URL}/ask", json=payload, timeout=30.0)
        if response.status_code >= 400:
            detail = response.json().get("detail", "요청 처리에 실패했습니다.")
            return None, f"오류 ({response.status_code}): {detail}"
        return response.json(), None
    except (httpx.ConnectError, httpx.TimeoutException):
        logger.warning("API 서버 연결 실패 (POST /ask, url=%s)", API_BASE_URL)
        return None, (
            "FAQ API 서버에 연결할 수 없습니다. "
            "먼저 FastAPI 서버(`uv run uvicorn api.main:app --reload`)를 실행해 주세요."
        )
    except httpx.HTTPError as exc:
        logger.warning("API 요청 중 오류 발생: %s", exc)
        return None, f"API 요청 중 오류가 발생했습니다: {exc}"


def render_sources(sources: list[dict]) -> None:
    """답변 아래에 근거 FAQ 번호와 제목을 작게 표시한다.

    Args:
        sources (list[dict]): {'faq_id': str, 'title': str} 형태의 출처 목록.

    Returns:
        None
    """
    if not sources:
        return
    formatted = " · ".join(f"{item['faq_id']} ({item['title']})" for item in sources)
    st.caption(f"참고 FAQ: {formatted}")


def main() -> None:
    """Streamlit IT 헬프데스크 FAQ 챗봇 화면을 렌더링한다.

    Args:
        없음

    Returns:
        None
    """
    st.set_page_config(page_title="에이랩 IT 헬프데스크 FAQ 챗봇", page_icon="💬")
    st.title("에이랩 IT 헬프데스크 FAQ 챗봇")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    categories, is_server_alive = fetch_categories()

    with st.sidebar:
        st.header("검색 옵션")
        if not is_server_alive:
            st.warning(
                "API 서버가 꺼져 있거나 연결할 수 없습니다.\n\n"
                "`uv run uvicorn api.main:app --reload` 명령으로 서버를 먼저 켜 주세요."
            )
        selected_label = st.selectbox(
            "분류 선택",
            options=["전체", *categories],
            index=0,
        )
        selected_category = None if selected_label == "전체" else selected_label

        if st.button("대화 기록 지우기", use_container_width=True):
            st.session_state.messages = []
            st.rerun()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message["role"] == "assistant":
                render_sources(message.get("sources", []))

    if prompt := st.chat_input("IT 헬프데스크에 궁금한 점을 물어보세요"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("FAQ를 찾아 답변을 작성하는 중..."):
                data, error_msg = request_answer(prompt, selected_category)

            if error_msg is not None:
                st.error(error_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg, "sources": []}
                )
            elif data is not None:
                answer_text = data.get("answer", "")
                sources = data.get("sources", [])
                st.markdown(answer_text)
                render_sources(sources)
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": answer_text,
                        "sources": sources,
                    }
                )


if __name__ == "__main__":
    main()
