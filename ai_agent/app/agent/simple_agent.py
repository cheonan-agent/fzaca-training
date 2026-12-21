# app/agent/simple_agent.py — 직접 만든 에이전트 (STEP 05 3장). 프레임워크 없이 루프의 원리를 담는다.
import json
import logging
import time
from dataclasses import dataclass, field

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import BaseTool

from app.schemas import ChatAnswer

logger = logging.getLogger(__name__)


@dataclass
class Step:
    """도구 호출 한 번의 기록 (실행 기록 = trace)"""

    tool: str
    args: dict
    result: str
    seconds: float


@dataclass
class AgentResult:
    answer: ChatAnswer | None
    steps: list[Step] = field(default_factory=list)
    stopped: str = "done"  # done | max_steps
    llm_calls: int = 0 


class SimpleAgent:
    """관찰 → 판단 → 행동을 반복하는 에이전트.

    - 도구는 LangChain 도구(BaseTool)를 받는다. 이름 · 설명 · 인자 모양 · 실행이 한 객체에 들어 있다(공통 도구 인터페이스).
    - 마지막 답은 ChatAnswer 모양으로 받는다. ChatAnswer를 '답하기 도구'로 함께 등록하고,
      매 차례 도구를 꼭 하나 고르게 한다(tool_choice="any"). LLM이 ChatAnswer를 고르면 끝난다.
    """

    def __init__(self, model, tools: list[BaseTool], system_prompt: str, max_steps: int = 6):
        self.tools = {t.name: t for t in tools}
        self.model = model.bind_tools([*tools, ChatAnswer], tool_choice="any")
        self.system_prompt = system_prompt
        self.max_steps = max_steps

    async def run(self, question: str, history: list[dict] | None = None) -> AgentResult:
        messages: list[BaseMessage] = [SystemMessage(self.system_prompt)]
        for m in history or []:  # 앞 대화 (STEP 04의 /ask와 같은 모양)
            messages.append(HumanMessage(m["content"]) if m["role"] == "user" else AIMessage(m["content"]))
        messages.append(HumanMessage(question))
        result = AgentResult(answer=None)

        for _ in range(self.max_steps):
            ai: AIMessage = await self.model.ainvoke(messages)  # ① 판단: 다음에 무엇을 할지 LLM이 고른다
            messages.append(ai)
            if not ai.tool_calls:  # 도구를 고르지 않고 글로 답했다 (드물다) → 그 글을 답으로 쓴다
                result.answer = ChatAnswer(answer=ai.text, category="기타", found_in_rules=False, sources=[])
                return result
            for call in ai.tool_calls:
                if call["name"] == "ChatAnswer":  # 답하기 도구를 골랐다 → 끝
                    result.answer = ChatAnswer(**call["args"])
                    return result
                observation, seconds = await self._call_tool(call)  # ② 행동: 도구를 실제로 실행한다
                result.steps.append(Step(call["name"], call["args"], observation, seconds))
                messages.append(ToolMessage(observation, tool_call_id=call["id"]))  # ③ 관찰: 결과를 돌려준다

        logger.warning("최대 단계(%d)에 도달해 멈췄다", self.max_steps)
        result.stopped = "max_steps"
        return result

    async def _call_tool(self, call: dict) -> tuple[str, float]:
        """도구를 실행하고 결과를 글로 돌려준다. 실패해도 멈추지 않고, 실패했다는 사실을 LLM에게 알려 준다."""
        start = time.perf_counter()
        tool = self.tools.get(call["name"])
        if tool is None:
            return f"오류: '{call['name']}'라는 도구는 없다", 0.0
        try:
            output = await tool.ainvoke(call["args"])
        except Exception as e:  # 도구 오류도 '관찰'이다 — LLM이 보고 다른 방법을 고를 수 있다
            logger.exception("도구 실행 실패: %s", call["name"])
            output = f"오류: {type(e).__name__}: {e}"
        text = output if isinstance(output, str) else json.dumps(output, ensure_ascii=False, default=str)
        logger.info("도구 %s(%s) → %s", call["name"], call["args"], text[:60])
        return text, time.perf_counter() - start

