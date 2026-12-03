# step02/json_break.py
import json

FENCE = "`" * 3  # 백틱 세 개 = 마크다운 코드 블록 표시

replies = [
    '{"answer": "규정에서 찾을 수 없습니다.", "category": "출장"}',
    FENCE + 'json\n{"answer": "규정에서 찾을 수 없습니다.", "category": "출장"}\n' + FENCE,
    '네, 요청하신 JSON입니다.\n{"answer": "규정에서 찾을 수 없습니다.", "category": "출장"}',
    '{"답변": "규정에서 찾을 수 없습니다.", "분류": "출장"}',
]

for i, text in enumerate(replies, 1):
    try:
        data = json.loads(text)
        print(f"{i}. 성공 → answer = {data['answer']}")
    except json.JSONDecodeError as e:
        print(f"{i}. JSON 아님 → {e.msg}")
    except KeyError as e:
        print(f"{i}. 키 없음 → {e}")