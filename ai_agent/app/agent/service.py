# app/agent/service.py — 챗봇이 쓰는 에이전트 (8장에서 완성한다)
from langchain_core.messages import AIMessage, ToolMessage


def extract_steps(messages: list) -> list[dict]:
    """메시지 목록에서 '어떤 도구를 어떤 인자로 불러 무엇을 받았나'만 뽑는다."""
    results = {m.tool_call_id: m.text for m in messages if isinstance(m, ToolMessage)}
    steps = []
    for m in messages:
        if isinstance(m, AIMessage):
            for call in m.tool_calls:
                if call["name"] != "ChatAnswer" and call["id"] in results:  # 답을 만드는 호출은 뺀다
                    steps.append({"tool": call["name"], "args": call["args"], "result": results[call["id"]]})
    return steps