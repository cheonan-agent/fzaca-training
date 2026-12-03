# step02/reason_first.py
from openai import OpenAI
from pydantic import BaseModel, Field

from app.config import MODEL_NAME

client = OpenAI()

RULE = "제2조: 입사 1년 미만 직원은 매월 1일의 연차가 발생한다. 연차는 사용일 3일 전까지 전자결재로 신청한다."
QUESTION = "입사 8개월 됐고 연차를 2일 썼어. 다음 주에 7일 연속으로 쉴 수 있어?"


class ConclusionFirst(BaseModel):
    possible: bool = Field(description="쉴 수 있으면 true")
    remaining_days: int = Field(description="남은 연차 일수")
    reasoning: str = Field(description="계산 과정")


class ReasoningFirst(BaseModel):
    reasoning: str = Field(description="관련 조항과 계산 과정을 먼저 적는다")
    remaining_days: int = Field(description="남은 연차 일수")
    possible: bool = Field(description="쉴 수 있으면 true")


for schema in [ConclusionFirst, ReasoningFirst]:
    r = client.responses.parse(
        model=MODEL_NAME,
        instructions=f"아래 규정만 근거로 판단한다.\n{RULE}",
        input=QUESTION,
        text_format=schema,
        reasoning={"effort": "none"},
    )
    print(schema.__name__, r.output_parsed)