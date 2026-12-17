# app/models.py
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Role = Literal["system", "user", "assistant"]
BANNED = ("비밀번호", "주민번호", "계좌")

class Message(BaseModel):
    role: Role
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def strip_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("내용이 비어 있다")
        return value


SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{1,64}$"  # 영문·숫자·_·-만, 64자까지 (파일 이름으로 쓰기 때문)


class ChatRequest(BaseModel):
    session_id: str = Field(pattern=SESSION_ID_PATTERN, examples=["user01"])
    message: str = Field(min_length=1, max_length=2000, examples=["연차는 며칠이야?"])

    @field_validator("message")
    @classmethod
    def block_sensitive(cls, value: str) -> str:
        if any(word in value for word in BANNED):
            raise ValueError("민감한 정보는 입력할 수 없다")
        return value

class ChatResponse(BaseModel):
    session_id: str
    reply: str
    turns: int
    category: str = "기타"
    found_in_rules: bool = False
    sources: list[str] = []


class ConversationData(BaseModel):
    session_id: str
    messages: list[Message] = []