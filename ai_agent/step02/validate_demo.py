# step02/validate_demo.py
from pydantic import ValidationError

from app.schemas import ChatAnswer

samples = [
    '{"answer": "출장 보고서는 5영업일 이내에 제출합니다.", "category": "출장", "found_in_rules": true, "sources": ["제3조"]}',
    '{"answer": "연차는 3일 전까지 신청합니다.", "category": "휴가", "found_in_rules": true, "sources": ["제2조"]}',
    '{"answer": "규정에서 찾을 수 없습니다.", "category": "기타"}',
]

for text in samples:
    try:
        result = ChatAnswer.model_validate_json(text)
        print("통과:", result.category, result.sources)
    except ValidationError as e:
        print(f"실패: {e.error_count()}개 오류")
        for err in e.errors():
            print(f"  - {err['loc'][0]}: {err['msg']}")