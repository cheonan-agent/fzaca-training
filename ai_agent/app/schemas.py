# app/schemas.py
from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["근무시간", "연차", "출장", "보안", "교육", "기타"]


class ChatAnswer(BaseModel):
    """사내 규정 도우미의 답변"""

    answer: str = Field(description="사용자에게 보여 줄 답변. 3문장 이내, 존댓말")
    category: Category = Field(
        description="질문 분류. 반차·휴가는 연차, 노트북 반출·문서 전송은 보안, 규정과 무관하면 기타"
    )
    found_in_rules: bool = Field(description="제공된 규정에서 답의 근거를 찾았으면 true, 아니면 false")
    sources: list[str] = Field(description="근거 조항 번호 목록. 예: ['제3조']. 근거가 없으면 빈 리스트")
    """
    # 확장 — app/schemas.py에 추가하는 칸
        follow_up: str | None = Field(
            description="질문이 모호해서 답하기 어려울 때 사용자에게 되물을 질문 한 문장. 바로 답할 수 있으면 null"
        )
    """