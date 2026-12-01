# 사내 규정 도우미 v0.1

사내 규정에 대해 질문하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키를 넣는다.

## 실행
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)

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