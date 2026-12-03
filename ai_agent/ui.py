# ui.py
import uuid

import requests
import streamlit as st

API_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="사내 규정 도우미", page_icon="💬")
st.title("💬 사내 규정 도우미")

# ① 브라우저 탭마다 고유한 세션 ID
if "session_id" not in st.session_state:
    st.session_state.session_id = st.query_params.get("session_id") or uuid.uuid4().hex[:8]

session_id = st.session_state.session_id
st.query_params["session_id"] = session_id   # URL에 항상 반영
# ② 사이드바: 세션 정보와 초기화
with st.sidebar:
    st.caption(f"세션 ID: {session_id}")
    if st.button("대화 초기화"):
        requests.delete(f"{API_URL}/chat/{session_id}", timeout=10)
        st.rerun()

# ③ 대화 기록은 서버에서 받아온다
try:
    history = requests.get(f"{API_URL}/chat/{session_id}/history", timeout=10).json()
except requests.ConnectionError:
    st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
    st.stop()

for m in history:
    with st.chat_message(m["role"]):  
        st.markdown(m["content"])       # streamlit이 ui.py를 계속해서 새로고침한다는게 잘 이해가 가진 않지만, 
                                        # uuid로 만든 session json파일을 참조해서 마크다운으로 실시간으로 보여준다

# ④ 새 질문은 서버에 보낸다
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
            if data["found_in_rules"]:
                badge = "📘 근거: " + ", ".join(data["sources"])
            else:
                badge = "❔ 규정에서 찾지 못함"
            st.caption(f"분류: {data['category']} · {badge}")
        else:
            st.error(f"오류({r.status_code}): {r.json().get('detail')}")