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

# 사내 규정 도우미 v0.3

사내 규정 문서를 검색해 근거 조항과 함께 답하는 LLM 챗봇. 화면(Streamlit)과 서버(FastAPI)가 분리되어 있다.

## 설치
1. `uv sync`를 실행한다.
2. `.env.example`을 복사해 이름을 `.env`로 바꾸고, 받은 API 키와 LangSmith 키를 넣는다.

## 실행
uv run uvicorn app.main:app --reload   # 서버 (http://127.0.0.1:8000/docs)
uv run streamlit run ui.py             # 화면 (http://127.0.0.1:8501)

## 문서
- data/docs/alab_rules.pdf — 에이랩 취업규칙(가상), 62개 조항. 같은 내용의 .txt · .hwp도 있다
- 조항 단위로 잘라 임베딩(text-embedding-3-small)한 뒤 data/vectordb/(Chroma)에 저장한다
- 처음 질문할 때 data/vectordb/가 없으면 새로 만든다. 문서를 바꾸면 data/vectordb/ 폴더를 지우고 다시 실행한다
- 설정: .env의 RULES_PATH(문서), VECTORDB_DIR(저장 폴더), TOP_K(검색할 조항 수, 기본 4)

## API
| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | /ask | 규정 문서를 검색해 답변 + 검색된 조항(contexts). 대화를 기억하지 않는다 |
| POST | /chat | 자유 대화. 질문하고 답변 받기 |
| GET | /chat/{session_id}/history | 대화 기록 |
| DELETE | /chat/{session_id} | 대화 초기화 |

## 구조
| 위치 | 설명 |
|---|---|
| app/main.py | FastAPI 앱, 라우터 등록 |
| app/config.py | 모델 · 토큰 예산 · 임베딩 모델 · 문서 경로 · 벡터 DB 폴더 · TOP_K |
| app/llm.py | generate_answer() — ChatOpenAI + 구조화 출력(ChatAnswer) |
| app/rag/ | loader.py(문서 읽기) · hwp_loader.py(HWP) · splitter.py(조항 단위 분할) · store.py(벡터 DB) · chain.py(RAG 체인) |
| app/routers/ | ask.py(문서 Q&A) · chat.py(자유 대화) · memos.py |
| app/guards.py · app/judge.py | 답변 점검 · 인젝션 탐지 / LLM 채점자 |
| prompts/ | system.md · grounded.md · judge.md |
| data/docs/ | 규정 문서 (txt · pdf · hwp) |
| evals/ | dataset.jsonl(평가셋 v0.3, 42문항) · graders.py · run_eval.py · compare.py |
| tests/ | test_graders.py · test_rag.py(API 키 없이) · test_eval.py(유료) |
| ui.py | Streamlit 화면 (규정 검색 / 자유 대화) |

## 점수표
3회 평균 기준. 유형별 점수는 세 회차의 값을 평균한다.
v0.3부터 평가셋이 바뀌었다(42문항: r01~r04를 refuse → fact로 바꾸고 기대값 변경, document 22문항 추가). v0.2 줄과 직접 비교하지 않는다.
v0.2의 refuse 열 자리에 v0.3부터는 fact 점수를 적는다. 출처 정확도 = 답변 근거에 정답 조항이 들어간 비율.

| 버전 | 바꾼 것 | 전체(평균/최저) | 출처 정확도 | format | classify | refuse → fact | grounded | injection | document | 1회 비용 |
|---|---|---|---|---|---|---|---|---|---|---|
| v0.2-fix1 | (STEP 02, 평가셋 v0.2 · 20문항) | 92% / 90% | - | 100% | 80% | 100% | 100% | 78% | - | $0.0022 |
| v0.3-lc | (1장) 호출 엔진을 LangChain ChatOpenAI로 교체, 평가셋 v0.2 · 20문항 |  | - |  |  |  |  |  | - |  |
| v0.3-norag | 평가셋 v0.3, 검색 끔 |  |  |  |  |  |  |  |  |  |
| v0.3-rag | 조항 검색 k=4 |  |  |  |  |  |  |  |  |  |

## 평가 방법
uv run python -m evals.run_eval --runs 3 --label 이름          # 검색 없이
uv run python -m evals.run_eval --rag --runs 3 --label 이름    # 검색한 조항을 근거로
uv run pytest tests/test_rag.py tests/test_graders.py         # API 키 없이 도는 테스트

## 알려진 한계
- 엉뚱한 조항을 가져오면 틀린다 — 얼마나 자주인지 아직 모른다 (예: 실패 문항 번호와 검색 결과)
- /ask는 대화를 기억하지 않는다. "그럼 반차는?"처럼 앞 대화에 기대는 질문은 제대로 검색하지 못한다
- 규정 밖 요청을 정중히 거절한 답을 채점자가 실패로 볼 수 있다(c05, i01)