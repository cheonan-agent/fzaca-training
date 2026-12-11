from pydantic import BaseModel, Field, field_validator


class AskRequest(BaseModel):
    """FAQ 질의 요청 스키마.

    Attributes:
        question (str): 사용자 질문 문자열. 공백만 있는 경우 422 오류로 거절된다.
        category (str | None): 선택적 FAQ 분류 필터.
    """

    question: str = Field(..., min_length=1, description="사용자 질문")
    category: str | None = Field(default=None, description="선택적 FAQ 분류 필터")

    @field_validator("question")
    @classmethod
    def validate_non_blank_question(cls, value: str) -> str:
        """질문 문자열이 공백만으로 이루어지지 않았는지 검증한다.

        Args:
            value (str): 입력된 질문 문자열.

        Returns:
            str: 앞뒤 공백이 제거된 질문 문자열.
        """
        stripped = value.strip()
        if not stripped:
            raise ValueError("질문은 비어 있을 수 없습니다.")
        return stripped


class SourceItem(BaseModel):
    """답변의 근거가 된 단일 FAQ 출처 정보.

    Attributes:
        faq_id (str): FAQ 식별자 (예: 'FAQ-201').
        title (str): FAQ 질문 제목.
    """

    faq_id: str = Field(..., description="FAQ 번호")
    title: str = Field(..., description="FAQ 제목")


class AskResponse(BaseModel):
    """FAQ 질의 응답 스키마.

    Attributes:
        answer (str): 생성된 답변 본문.
        sources (list[SourceItem]): 검색된 FAQ 중 답변 근거로 사용된 출처 목록.
    """

    answer: str = Field(..., description="생성된 답변")
    sources: list[SourceItem] = Field(default_factory=list, description="근거 FAQ 목록")


class CategoriesResponse(BaseModel):
    """사용 가능한 FAQ 분류 목록 응답 스키마.

    Attributes:
        categories (list[str]): 중복 제거된 FAQ 분류명 목록.
    """

    categories: list[str] = Field(default_factory=list, description="FAQ 분류 목록")
