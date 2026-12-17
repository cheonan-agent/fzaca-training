# app/conversation.py
from app.storage import load_conversation, save_conversation
from pydantic import ValidationError

from app.models import Message as MessageModel

Message = dict[str, str]

# 사용자 정의 예외 클래스
class ConversationError(Exception): # Exception 물려받음(상속)
    """대화 처리 중 발생하는 에러"""


class Conversation:
    ALLOWED_ROLES = {"system", "user", "assistant"}           # 클래스 변수

    def __init__(self, session_id: str, system_prompt: str | None = None):
        self.session_id = session_id                         # 인스턴스 변수
        self.messages: list[Message] = []
        if system_prompt:
            self.add("system", system_prompt)

    def add(self, role: str, content: str) -> None:
        try:
            message = MessageModel(role=role, content=content)
        except ValidationError as e:
            raise ConversationError("올바르지 않은 메시지다") from e
        self.messages.append(message.model_dump())

    def last(self, n: int = 2) -> list[Message]:
        return self.messages[-n:]

    @property
    def user_turns(self) -> int:
        return sum(1 for m in self.messages if m["role"] == "user")

    def to_text(self, show_system: bool = False) -> str:
        lines = []
        for m in self.messages:
            if m["role"] == "system" and not show_system:
                continue
            lines.append(f"[{m['role']}] {m['content']}")
        return "\n".join(lines)

    def save(self) -> None:
        save_conversation(self.session_id, self.messages)

    @classmethod
    def load(cls, session_id: str) -> "Conversation":
        conv = cls(session_id)
        conv.messages = load_conversation(session_id)
        return conv

    def __len__(self) -> int:
        return len(self.messages)

    def __str__(self) -> str:
        return f"Conversation({self.session_id}, 메시지 {len(self)}개)"

    def clear(self) -> None:
        self.messages = [m for m in self.messages if m["role"] == "system"]

    @property
    def last_question(self) -> str | None:
        for m in reversed(self.messages):
            if m["role"] == "user":
                return m["content"]
        return None