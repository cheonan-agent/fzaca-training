# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 개요

교육 과정 실습 저장소다. 결과물은 **사내 규정 도우미 챗봇**(FastAPI 서버 + Streamlit 화면)이고, 코드·주석·문서는 한국어로 쓴다. git 루트는 한 단계 위(`fzaca-training/`)이며 아래 명령은 모두 `ai_agent/`에서 실행한다.

- `app/`, `prompts/`, `evals/`, `tests/`, `ui.py`: 계속 키워 가는 서비스 코드
- `step01/`~`step03/`: 장별 실습 스크립트. 과거 코드라 일부는 지금의 `app/`과 맞지 않는다
- `notion/`: 날짜별 학습 노트

## 명령

```bash
uv sync                                  # 설치 (Python 3.13)
uv run uvicorn app.main:app --reload     # 서버 http://127.0.0.1:8000/docs
uv run streamlit run ui.py               # 화면 http://127.0.0.1:8501 (서버를 먼저 띄운다)
uv run python -m step03.split_long       # 실습 스크립트는 -m으로 실행 (app 패키지를 import한다)

uv run pytest tests/test_graders.py      # 무료 테스트
uv run pytest tests/test_graders.py::test_wrong_category_fails   # 테스트 하나

uv run python -m evals.run_eval --runs 3 --label 이름 [--with-rules]
uv run python -m evals.compare 이전.json 이후.json                 # evals/results/ 결과 비교
```

**비용 주의:** 인자 없는 `uv run pytest`는 `tests/test_eval.py`까지 실행해 실제 LLM을 호출한다 (`MIN_PASS_RATE`, 기본 0.8). `evals.run_eval`도 마찬가지다.

린트·포맷 도구는 설정되어 있지 않다.

## 구조

### 요청 흐름
`ui.py` → HTTP → `app/routers/chat.py` → `Conversation`/`storage.py`(`data/conversations/{session_id}.json`) → `history.trim_by_tokens` → `llm.generate_answer` → `guards` 점검 → 응답

- LLM 호출은 LangChain `ChatOpenAI`(Responses API)의 구조화 출력이며 결과 형식은 `schemas.ChatAnswer`다. 모든 호출 오류는 `LLMError`로 바꾸고 라우터가 503으로 응답한다.
- `models.py`는 HTTP 요청·응답과 메시지 검증, `schemas.py`는 LLM 출력 형식이다.
- `session_id`는 파일 이름이 되므로 `SESSION_ID_PATTERN` 검증을 거쳐야 한다.
- 시스템 프롬프트는 세션 파일에 저장되므로 `prompts/system.md`를 고쳐도 기존 세션에는 반영되지 않는다.
- `routers/memos.py`는 챗봇과 별개인 연습용 CRUD다.

### 프롬프트
`prompts/*.md`를 `app.prompts.load_prompt()`가 읽어 `{{키}}`를 채운다. 채우지 않은 자리가 있으면 예외가 난다. `system.md`는 서비스, `grounded.md`(규정 본문 주입)는 평가, `judge.md`는 채점자(`app/judge.py`)가 쓴다.

### 규정 검색(RAG)은 아직 연결 전
`app/rag/`의 `loader.load_document()`(txt·md·pdf·hwp·docx) → `splitter.split_by_article()`(조항 1개 = 청크 1개, `article`·`title`·`chapter` 메타데이터)는 `step03/`에서만 쓴다. **서비스는 규정 본문을 LLM에 전달하지 않으므로** 규정을 모른다. 벡터 검색은 구현되어 있지 않다.

### 평가
`evals/dataset.jsonl` 문항을 3단계로 채점한다: 스키마 → 규칙(`graders.grade_rule`, `app/guards.py` 재사용) → LLM 채점자. 규칙에서 떨어지면 채점자를 부르지 않는다. 답변 생성과 채점은 같은 근거(context)를 봐야 한다. `grade_judge`의 지연 import는 규칙 테스트가 API 키 없이 돌게 하려는 것이다. 버전별 점수표는 `README.md`에 있다.

평가는 라우터를 거치지 않고 `generate_answer`를 직접 부르므로 `chat.py`의 변경은 점수에 반영되지 않는다.

## 설정

값은 `.env` → `app/config.py`로 읽는다.

- `.env`는 `.gitignore`에 있지만 **git이 이미 추적 중**이다. `git add -A`나 `git commit -a`를 쓰지 말고 파일을 골라 스테이징한다.
- `.env.example`을 복사한 뒤 쓰지 않는 항목은 지운다. 빈 값은 기본값을 덮어써서 `int("")` 오류가 날 수 있다.
- 출력 토큰 한도의 실제 변수명은 `MAX_OUTPUT_TOKENS`다 (`.env.example`의 `MAX_TOKENS`는 읽지 않는다).
