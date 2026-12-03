# step02/manual_retry.py
from openai import OpenAI
from pydantic import ValidationError

from app.config import MODEL_NAME, REASONING_EFFORT, SYSTEM_PROMPT
from app.schemas import ChatAnswer

client = OpenAI()

FORMAT_GUIDE = """

# 출력 형식
반드시 아래 모양의 JSON 하나만 출력한다. 다른 글자는 쓰지 않는다.
{"answer": "답변", "category": "근무시간, 연차, 출장, 보안, 교육, 기타 중 하나", "found_in_rules": true 또는 false, "sources": ["제n조"]}"""


def extract_json(text: str) -> str:
    """앞뒤에 설명이나 코드 블록 표시가 붙어 있어도 { 부터 } 까지만 잘라 낸다."""
    start, end = text.find("{"), text.rfind("}")
    return text[start : end + 1] if start != -1 else text


def ask_structured(question: str, max_attempts: int = 3) -> ChatAnswer:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT + FORMAT_GUIDE},
        {"role": "user", "content": question},
    ]
    for attempt in range(1, max_attempts + 1):
        r = client.responses.create(model=MODEL_NAME, input=messages, reasoning={"effort": REASONING_EFFORT})
        try:
            return ChatAnswer.model_validate_json(extract_json(r.output_text))
        except ValidationError as e:
            print(f"  {attempt}번째 시도 실패: {e.error_count()}개 오류")
            messages += [
                {"role": "assistant", "content": r.output_text},
                {"role": "user", "content": f"형식이 틀렸다. 아래 오류를 고쳐서 JSON만 다시 출력한다.\n{e}"},
            ]
    raise ValueError(f"{max_attempts}번 시도했지만 형식을 맞추지 못했다")


if __name__ == "__main__":
    for q in ["오후 반차 쓰면 몇 시에 퇴근해?", "출장 보고서는 언제까지 내?"]:
        print(f"Q. {q}")
        print(f"A. {ask_structured(q)}\n")
        