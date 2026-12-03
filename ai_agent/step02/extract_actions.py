# step02/extract_actions.py
from openai import OpenAI
from pydantic import BaseModel, Field

from app.config import MODEL_NAME, REASONING_EFFORT

client = OpenAI()


class ActionItem(BaseModel):
    owner: str = Field(description="담당자 이름. 정해지지 않았으면 '미정'")
    task: str = Field(description="할 일 한 줄")
    due: str | None = Field(description="기한. 회의록에 없으면 null")


class MeetingNote(BaseModel):
    summary: str = Field(description="회의 내용 두 문장 요약")
    decisions: list[str] = Field(description="결정된 사항")
    action_items: list[ActionItem] = Field(description="할 일 목록")


MINUTES = """[주간 회의] 참석: 김민수, 이지은, 박서준
- 사내 규정 도우미 데모를 다음 주 금요일에 하기로 함
- 이지은: 평가 문항 20개를 수요일까지 정리
- 박서준: 로그에 개인정보가 남는지 점검. 기한은 정하지 않음
- 데모 장소는 아직 미정, 누가 잡을지도 안 정함"""

r = client.responses.parse(
    model=MODEL_NAME,
    instructions="회의록에서 정보를 뽑는다. 회의록에 없는 내용은 만들지 않는다.",
    input=MINUTES,
    text_format=MeetingNote,
    reasoning={"effort": REASONING_EFFORT},
)
note = r.output_parsed
print(note.summary)
print("결정:", note.decisions)
for item in note.action_items:
    print(f"- [{item.owner}] {item.task} (기한: {item.due or '없음'})")
    print(f'\n\n\n{item}')
    break