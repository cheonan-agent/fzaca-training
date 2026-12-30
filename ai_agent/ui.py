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

# ② 사이드바: 모드 선택, 대화 이어 묻기, 세션 정보, 초기화
with st.sidebar:
    mode = st.radio("모드", ["업무 도우미 (/agent)", "규정 검색 (/ask)", "자유 대화 (/chat)"])
    employee_id = st.selectbox("직원", ["E001", "E002", "E003"])
    follow_up = st.checkbox("앞 대화 이어서 묻기", value=True)  # STEP 04: 끄면 질문 하나씩 따로 검색한다
    st.caption(f"세션 ID: {session_id}")
    if st.button("대화 초기화"):
        requests.delete(f"{API_URL}/chat/{session_id}", timeout=10)
        st.session_state.ask_log = []
        st.session_state.agent_log = []  # STEP 05
        st.session_state.pending = None  # STEP 06
        st.session_state.agent_round = st.session_state.get("agent_round", 0) + 1  # STEP 06: 새 대화방 번호 → 서버 기억도 새로
        st.rerun()


def show_badge(data: dict) -> None:
    """분류와 근거 조항을 답변 아래에 작게 보여 준다."""
    if data["found_in_rules"]:
        badge = "📘 근거: " + ", ".join(data["sources"])
    else:
        badge = "❔ 규정에서 찾지 못함"
    st.caption(f"분류: {data['category']} · {badge}")


def show_contexts(contexts: list[dict]) -> None:
    """검색으로 찾은 조항을 접힌 상자에 보여 준다. 리랭커를 켰으면 점수도 보여 준다."""
    with st.expander(f"검색된 조항 {len(contexts)}개"):
        for c in contexts:
            score = f" · 리랭커 점수 {c['rerank_score']:.3f}" if c.get("rerank_score") is not None else ""
            st.markdown(f"**{c['article']} ({c['title']})**{score}")
            st.caption(c["text"])


def show_search_query(question: str, data: dict) -> None:
    """검색에 쓴 질문이 원래 질문과 다르면 보여 준다 (앞 대화를 보고 다시 쓴 질문)."""
    if data["search_query"] != question:
        st.caption(f"🔎 검색한 질문: {data['search_query']}")


def ask_history() -> list[dict]:
    """최근 질문 3개와 답을 /ask의 history 모양으로 만든다."""
    turns = []
    for item in st.session_state.ask_log[-3:]:
        turns.append({"role": "user", "content": item["question"]})
        turns.append({"role": "assistant", "content": item["data"]["answer"]})
    return turns


# ui.py — 바뀐 부분 ② 도우미 함수 추가 (ask_history 아래)
def show_steps(steps: list[dict]) -> None:
    """에이전트가 쓴 도구를 순서대로 보여 준다."""
    if not steps:
        st.caption("🧰 도구를 쓰지 않고 답했다")
        return
    with st.expander(f"🧰 도구 {len(steps)}번 사용: " + " → ".join(s["tool"] for s in steps)):
        for i, s in enumerate(steps, 1):
            st.markdown(f"**{i}. {s['tool']}** `{s['args']}`")
            st.caption(s["result"])


# ui.py — 바뀐 부분 ② 도우미 함수 추가 (show_steps 아래)
def agent_thread() -> str:
    """서버가 기억하는 대화방 번호. '대화 초기화'를 누를 때마다 바뀐다 (STEP 06)"""
    return f"{session_id}-{st.session_state.get('agent_round', 0)}"


def call_agent(path: str, payload: dict) -> dict | None:
    """/agent 또는 /agent/resume을 부른다. 실패하면 화면에 오류를 보이고 None"""
    try:
        with st.spinner("도구를 골라 처리하는 중..."):
            r = requests.post(f"{API_URL}{path}", json=payload, timeout=180)
    except requests.ConnectionError:
        st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
        return None
    if r.status_code != 200:
        st.error(f"오류({r.status_code}): {r.json().get('detail')}")
        return None
    return r.json()


def record(question: str, data: dict) -> None:
    """응답을 화면 기록에 남긴다. 승인 대기면 기록 대신 pending에 둔다."""
    if data["pending"]:
        st.session_state.pending = {"question": question, "data": data}
    else:
        st.session_state.agent_log.append({"question": question, "data": data})


def approval_card(pending: dict) -> dict | None:
    """승인을 기다리는 작업을 보여 주고, 누른 버튼에 맞는 결정을 돌려준다."""
    args = pending["args"]
    st.warning(f"⏸ 승인이 필요합니다: **{pending['tool']}**")
    st.markdown(f"- 시작일: {args.get('start')}\n- 일수: {args.get('days')}일\n- 사유: {args.get('reason')}")
    days = st.number_input("일수 고치기", min_value=0.5, max_value=30.0, step=0.5, value=float(args.get("days", 1)))
    reason = st.text_input("거절 사유")
    approve, edit, reject = st.columns(3)
    if approve.button("✅ 승인"):
        return {"type": "approve"}
    if edit.button("✏️ 고쳐서 승인"):
        return {"type": "edit", "args": {"days": days}}
    if reject.button("❌ 거절"):
        return {"type": "reject", "reason": reason}
    return None


# ui.py — 바뀐 부분 ③ 업무 도우미 모드 (STEP 05의 "③-1 업무 도우미 모드" 블록 전체를 바꾼다)
# ③-1 업무 도우미 모드 (STEP 05 → 06) — 앞 대화는 서버가 기억한다. 신청은 승인 카드에서 결정한다
if mode.startswith("업무 도우미"):
    st.session_state.setdefault("agent_log", [])
    st.session_state.setdefault("pending", None)
    if st.session_state.get("agent_employee") != employee_id:  # 직원을 바꾸면 앞 직원의 화면 기록을 비운다
        st.session_state.agent_log = []
        st.session_state.pending = None
        st.session_state.agent_employee = employee_id
    for item in st.session_state.agent_log:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            st.markdown(item["data"]["answer"])
            show_badge(item["data"])
            show_steps(item["data"]["steps"])

    if pending := st.session_state.pending:  # 승인 대기 중: 새 질문 대신 결정부터 받는다
        with st.chat_message("user"):
            st.markdown(pending["question"])
        with st.chat_message("assistant"):
            if decision := approval_card(pending["data"]["pending"]):
                payload = {"employee_id": employee_id, "thread_id": agent_thread(), **decision}
                if data := call_agent("/agent/resume", payload):
                    st.session_state.pending = None
                    record(pending["question"], data)
                    st.rerun()
        st.stop()

    if question := st.chat_input("무엇을 도와드릴까요?"):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            payload = {"question": question, "employee_id": employee_id, "thread_id": agent_thread()}  # history를 보내지 않는다
            if data := call_agent("/agent", payload):
                record(question, data)
                st.rerun()
    st.stop()


# ③ 규정 검색 모드 — /ask는 대화를 저장하지 않으므로 화면 기록은 session_state에 두고, 보낼 때 함께 보낸다
if mode.startswith("규정 검색"):
    if "ask_log" not in st.session_state:
        st.session_state.ask_log = []
    for item in st.session_state.ask_log:
        with st.chat_message("user"):
            st.markdown(item["question"])
        with st.chat_message("assistant"):
            show_search_query(item["question"], item["data"])
            st.markdown(item["data"]["answer"])
            show_badge(item["data"])
            show_contexts(item["data"]["contexts"])

    if question := st.chat_input("규정에 대해 질문하세요"):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            payload = {"question": question, "history": ask_history() if follow_up else []}
            try:
                with st.spinner("규정을 찾아 답변을 만드는 중..."):
                    r = requests.post(f"{API_URL}/ask", json=payload, timeout=120)
            except requests.ConnectionError:
                st.error("서버에 연결할 수 없다. FastAPI 서버가 실행 중인지 확인한다.")
                st.stop()
            if r.status_code == 200:
                data = r.json()
                show_search_query(question, data)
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