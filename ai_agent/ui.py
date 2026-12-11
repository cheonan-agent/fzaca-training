# ui.py
import uuid

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="사내 규정 도우미", page_icon="💬")
st.title("💬 사내 규정 도우미")

# ① 브라우저 탭마다 고유한 세션 ID
if "session_id" not in st.session_state:
    st.session_state.session_id = uuid.uuid4().hex[:8]
session_id = st.session_state.session_id

# ② 사이드바: 모드 선택, 세션 정보, 초기화
with st.sidebar:
    mode = st.radio("모드", ["규정 검색 (/ask)", "자유 대화 (/chat)"])
    st.caption(f"세션 ID: {session_id}")
    if st.button("대화 초기화"):
        requests.delete(f"{API_URL}/chat/{session_id}", timeout=10)
        st.session_state.ask_log = []
        st.rerun()


def show_badge(data: dict) -> None:
    """분류와 근거 조항을 답변 아래에 작게 보여 준다."""
    if data["found_in_rules"]:
        badge = "📘 근거: " + ", ".join(data["sources"])
    else:
        badge = "❔ 규정에서 찾지 못함"
    st.caption(f"분류: {data['category']} · {badge}")


def show_contexts(contexts: list[dict]) -> None:
    """검색으로 찾은 조항을 접힌 상자에 보여 준다."""
    with st.expander(f"검색된 조항 {len(contexts)}개"):
        for c in contexts:
            st.markdown(f"**{c['article']} ({c['title']})**")
            st.caption(c["text"])


# ③ 규정 검색 모드 — /ask는 대화를 기억하지 않으므로 화면 기록은 session_state에 둔다
if mode.startswith("규정 검색"):
    if "ask_log" not in st.session_state:
        st.session_state.ask_log = []
    for item in st.session_state.ask_log:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            st.markdown(item["data"]["answer"])
            show_badge(item["data"])
            show_contexts(item["data"]["contexts"])

    if question := st.chat_input("규정에 대해 질문하세요"):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            try:
                with st.spinner("규정을 찾아 답변을 만드는 중..."):
                    r = requests.post(f"{API_URL}/ask", json={"question": question}, timeout=120)
            except requests.ConnectionError:
                st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
                st.stop()
            if r.status_code == 200:
                data = r.json()
                st.markdown(data["answer"])
                show_badge(data)
                show_contexts(data["contexts"])
                st.session_state.ask_log.append({"question": question, "data": data})
            else:
                st.error(f"오류({r.status_code}): {r.json().get('detail')}")
    st.stop()

# ④ 자유 대화 모드 — STEP 02까지의 화면 그대로 (대화 기록은 서버에서 받아온다)
try:
    history = requests.get(f"{API_URL}/chat/{session_id}/history", timeout=10).json()
except requests.ConnectionError:
    st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
    st.stop()

for m in history:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

if question := st.chat_input("질문을 입력하세요"):
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("답변을 만드는 중..."):
            r = requests.post(
                f"{API_URL}/chat",
                json={"session_id": session_id, "message": question},
                timeout=120,
            )
        if r.status_code == 200:
            data = r.json()
            st.markdown(data["reply"])
            show_badge(data)
        else:
            st.error(f"오류({r.status_code}): {r.json().get('detail')}")