# 사내 규정 도우미 v0.1

사내 규정에 대해 질문하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키를 넣는다.

## 실행
```bash
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)
```

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /chat | 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조
(완성 폴더 구조를 붙여 넣고, 파일마다 한 줄 설명)

## 알려진 한계
- 회사 규정을 모른다 (일반적인 답만 한다)
- ...

# 사내 규정 도우미 v0.2

## 점수표
3회 평균 기준. 유형별 점수는 세 회차의 값을 평균한다.

| 버전 | 바꾼 것 | 전체(평균/최저) | format | classify | refuse | grounded | injection | 1회 비용 |
|---|---|---|---|---|---|---|---|---|
| v0.2-base | 기준선 | 87% / 80% | 100% | 80% | 100% | 78% | 67% | $0.0022 |
| v0.2-fix1 | grounded.md에 "규정으로 판단할 수 있으면 답한다" 추가 | 92% / 90% | 100% | 80% | 100% | 100% | 78% | $0.0022 |

## 평가 방법
```python
uv run python -m evals.run_eval --runs 3 --label 이름
```

## 알려진 한계
- 회사 규정을 모른다. 규정 질문에는 대부분 "찾을 수 없습니다"라고 답한다
- 규정 밖 요청을 정중히 거절한 답을 채점자가 실패로 본다(c05, i01). 채점 기준 보완이 필요하다
