# step06/peek_create_agent.py — 1장: STEP 05의 create_agent 속을 들여다본다 (LLM을 부르지 않는다)
from langchain.agents import create_agent
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.agent.tools import add_business_days, search_rules
from app.schemas import ChatAnswer


class FakeModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):  # 그래프 모양만 볼 것이라 도구를 붙이는 척만 한다
        return self


agent = create_agent(FakeModel(messages=iter([])), [search_rules, add_business_days], response_format=ChatAnswer)
print("자료형:", type(agent).__name__)
print("노드:", list(agent.get_graph().nodes))
print(agent.get_graph().draw_mermaid())