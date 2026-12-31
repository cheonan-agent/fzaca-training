# 💬 사내 규정 도우미

사내 규정을 검색해 **근거 조항과 함께** 답하고, 연차 조회·신청까지 돕는 LLM 업무 도우미입니다.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C)

K-뉴딜 아카데미 「Agent 기반 서비스 개발자 과정」에서 만들고 있는 학습 프로젝트입니다. 단순 챗봇에서 시작해 RAG, 에이전트, 사람 승인 흐름을 차례로 더했고, 바꿀 때마다 평가셋으로 점수를 쟀습니다. 현재 버전은 v0.6입니다.

> 회사(에이랩 주식회사)와 취업규칙, 직원 정보는 모두 실습용으로 만든 가상 데이터입니다.

## 주요 기능

| 화면 모드 | API | 하는 일 |
|---|---|---|
| 업무 도우미 | `/agent` | 규정 검색, 내 연차 조회, 영업일 계산, 연차 신청 등의 도구를 골라 쓴다 |
| 규정 검색 | `/ask` | 관련 조항을 찾아 답변, 근거 조항, 조항 원문을 함께 보여 준다 |
| 자유 대화 | `/chat` | 규정 검색 없이 대화한다 |

- **사람 승인:** 연차 신청·취소는 실행 직전에 멈추고, 직원이 승인·수정·거절해야 이어집니다.
- **대화 기억:** 대화와 승인 대기 상태를 SQLite에 저장해 서버를 다시 켜도 남습니다. 오래된 대화는 요약합니다.
- **검색 방법 선택:** 벡터·키워드(BM25)·하이브리드 검색, 질문 다시 쓰기, 리랭커를 설정으로 조합합니다.
- **MCP 서버:** 규정 검색을 다른 MCP 클라이언트에서도 쓸 수 있습니다.

## 동작 방식

```mermaid
flowchart LR
    UI["Streamlit 화면"] --> API["FastAPI 서버"]
    API -->|"/agent"| AG["LangGraph 에이전트"]
    API -->|"/ask"| RAG["RAG 체인"]
    API -->|"/chat"| LLM["OpenAI LLM"]
    AG --> LLM
    RAG --> LLM
    AG --> TOOLS["도구"]
    TOOLS --> SEARCH["규정 검색기"]
    TOOLS --> HR[("인사 DB")]
    RAG --> SEARCH
    SEARCH --> VDB[("Chroma")]
```

에이전트는 다음 그래프로 돕니다.

```mermaid
flowchart LR
    S(["질문"]) --> C{"대화가 긴가?"}
    C -->|"예"| SUM["요약"] --> M["모델 판단"]
    C -->|"아니요"| M
    M -->|"일반 도구"| T["도구 실행"] --> M
    M -->|"신청 · 취소"| A["직원 승인 대기"] --> M
    M -->|"답변 준비됨"| E(["답변"])
```

규정 문서(txt·md·pdf·hwp·docx)는 조항 하나를 청크 하나로 나눕니다. 실습용 취업규칙은 62개 조항입니다.

## 평가 결과

**검색 방법 비교** (32문항, 상위 4개 조항, 2026-12-17 측정)

| 검색 방법 | Hit@4 | MRR | Recall@4 | 문항당 시간 |
|---|---|---|---|---|
| 벡터 (기본값) | 0.875 | 0.802 | 0.854 | 0.30초 |
| 하이브리드 | 0.969 | 0.893 | 0.932 | 0.29초 |
| 하이브리드 + 질문 다시 쓰기 | 1.000 | 0.948 | 0.964 | 1.90초 |
| 하이브리드 + Cross-Encoder 리랭커 | 1.000 | 0.964 | 0.964 | 5.62초 |

**답변 품질** (v0.3, 42문항 × 3회 평균): 규정 검색을 붙이자 통과율이 36%에서 92%로 올랐습니다.

**에이전트** (v0.6, 17문항 × 3회): 도구 선택 94%, 규칙 통과 98%, 승인 절차 준수 100%, 문항당 5.6초입니다.

직접 만든 소규모 평가셋의 결과입니다. 버전별 전체 기록은 [docs/CHANGELOG.md](docs/CHANGELOG.md)에 있습니다.

## 시작하기

Python 3.13, [uv](https://docs.astral.sh/uv/), OpenAI API 키가 필요합니다.

```bash
git clone https://github.com/cheonan-agent/fzaca-training.git
cd fzaca-training/ai_agent
uv sync
```

`ai_agent/.env` 파일을 만들고 아래 내용을 넣습니다. 나머지 설정은 기본값으로 동작합니다.

```dotenv
OPENAI_API_KEY=발급받은_키
```

실습용 인사 DB를 만듭니다. 첫 명령은 기존 `data/hr.db`를 지우고 새로 만듭니다. 연차 기록이 만든 해를 기준으로 하므로 해가 바뀌면 다시 실행합니다.

```bash
uv run python -m step05.make_hr_db
uv run python -m step06.add_requests_table
```

터미널 두 개에서 서버와 화면을 차례로 띄웁니다.

```bash
uv run uvicorn app.main:app --reload   # API 문서: http://127.0.0.1:8000/docs
uv run streamlit run ui.py             # 화면: http://127.0.0.1:8501
```

규정을 처음 검색할 때 벡터 DB(`data/vectordb/`)를 자동으로 만듭니다. 규정 문서를 바꿨다면 이 폴더를 지우고 다시 실행합니다.

이렇게 물어보세요.

- `할머니가 돌아가시면 휴가 며칠 받아?`
- `내 연차 며칠 남았어?`
- `다음 달 첫 월요일에 연차 하루 신청해 줘`

### 선택 설정

`.env`에 필요한 줄만 더합니다. 값을 비워 둔 줄은 오류를 낼 수 있으니 넣지 않습니다.

| 키 | 기본값 | 설명 |
|---|---|---|
| `MODEL_NAME` | `gpt-6-luna` | 사용할 OpenAI 모델 |
| `SEARCH_MODE` | `vector` | `vector` · `keyword` · `hybrid` |
| `QUERY_REWRITE` | `none` | `none` · `rewrite` · `multi` |
| `RERANKER` | `none` | `none` · `flashrank` · `cross-encoder` |
| `RAG_CHECK` | `false` | 에이전트가 찾은 조항을 채점하고, 부족하면 다시 검색 |
| `MCP_ENABLED` | `false` | MCP 시간 서버 사용 |
| `TAVILY_API_KEY` | 없음 | 넣으면 웹 검색 도구를 사용 |

전체 항목은 [app/config.py](app/config.py)에 있습니다.

## API

| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | `/agent` | 업무 도우미에게 질문. 승인이 필요하면 `pending`을 돌려준다 |
| POST | `/agent/resume` | 승인 대기 작업을 `approve` · `edit` · `reject`로 이어서 실행 |
| POST | `/ask` | 규정을 검색해 답변 |
| POST | `/chat` | 자유 대화 |
| GET | `/chat/{session_id}/history` | 자유 대화 기록 조회 |
| DELETE | `/chat/{session_id}` | 자유 대화 초기화 |

규정 검색 MCP 서버는 따로 실행합니다.

```bash
uv run python -m app.mcp_server          # stdio
uv run python -m app.mcp_server --http   # http://127.0.0.1:8001/mcp
```

## 테스트와 평가

```bash
# 가짜 LLM을 쓰는 테스트 (API 비용 없음)
uv run pytest --ignore=tests/test_eval.py

# 실제 API를 호출하는 평가 (비용 발생)
uv run python -m evals.retrieval --search hybrid --label 이름
uv run python -m evals.run_eval --rag --runs 3 --label 이름
uv run python -m evals.agent_eval --runs 3 --label 이름
```

인자 없이 `uv run pytest`를 실행하면 유료 평가인 `tests/test_eval.py`까지 돕니다.

## 폴더 구조

```text
ai_agent/
├── app/
│   ├── routers/      # API 엔드포인트
│   ├── agent/        # 에이전트 도구와 실행
│   ├── graph/        # LangGraph 그래프 (에이전트, 검색 결과 채점)
│   ├── rag/          # 문서 읽기, 조항 분할, 검색, 리랭킹
│   ├── guards.py     # 답변 점검, 프롬프트 인젝션 탐지
│   └── mcp_server.py # 규정 검색 MCP 서버
├── prompts/          # 프롬프트
├── evals/            # 평가셋과 채점 코드
├── tests/            # 테스트
├── data/docs/        # 실습용 취업규칙
├── step01/ ~ step06/ # 단계별 실습 코드
├── notion/           # 날짜별 학습 노트
└── ui.py             # Streamlit 화면
```

## 알려진 한계

- **인증이 없습니다.** 직원 번호를 요청으로 받으므로 다른 직원의 번호를 넣을 수 있습니다. 로컬 실습용으로만 사용하세요.
- 프롬프트 인젝션 의심 입력은 로그에 남길 뿐 차단하지 않습니다.
- 영업일 계산은 주말과 창립기념일만 제외하고, 법정 공휴일은 반영하지 않습니다.
- 연차 신청은 본인 승인까지만 구현했고, 부서장 승인 흐름은 없습니다.
