# rag_review — IT 헬프데스크 FAQ 챗봇

에이랩 IT 헬프데스크 FAQ(`data/helpdesk_faq.md`)로 답하는 RAG 챗봇을 단계별로 만드는 복습 프로젝트다.

## 작업 방식 (꼭 지킬 것)

- **요청한 단계만 구현한다.** 다음 단계의 파일이나 기능을 미리 만들지 않는다.
- 파일을 만들거나 고치기 전에 무엇을 어디에 만들지 먼저 짧게 설명한다.
- 구현이 끝나면 실행 명령을 알려 주고, 내가 직접 실행해 확인할 수 있게 한다.
- 모르는 라이브러리 API는 추측하지 말고 설치된 버전의 코드나 문서를 확인한다.

## 진행 단계

| 단계 | 내용 | 만드는 파일 |
| --- | --- | --- |
| 0 | 세팅과 첫 호출 | `rag/config.py`, `rag/llm.py`, `practice/s0_first_call.py` |
| 1 | 불러오기와 쪼개기 | `rag/loader.py`, `rag/splitter.py`, `practice/s1_split.py` |
| 2 | 임베딩과 Qdrant | `rag/store.py`, `practice/s2_qdrant.py` |
| 3 | 직접 만드는 RAG (체인 없이) | `practice/s3_rag_by_hand.py` |
| 4 | LCEL로 옮기기 | `rag/chain.py`, `practice/s4_lcel.py` |
| 5 | FAQ 챗봇 (FastAPI + Streamlit) | `api/`, `app_ui.py` |

- 이 표는 단계의 **범위**만 정한다. 단계별 세부 요건은 그때그때 내가 지시한다.
- 지금 단계의 파일만 만들고 고친다. 앞 단계 파일을 고쳐야 하면 먼저 이유를 말하고 확인을 받는다.

## 기술 스택 (바꾸지 않는다)

- Windows, Python 3.13, 패키지 관리는 **uv** (`uv add`, `uv run`). pip, conda를 쓰지 않는다.
- LLM: `langchain_openai.ChatOpenAI(model=MODEL_NAME, use_responses_api=True, reasoning={"effort": "none"})`
- 구조화 출력: Pydantic 모델 + `with_structured_output()`
- 임베딩: `OpenAIEmbeddings(model="text-embedding-3-small", check_embedding_ctx_length=False)`
- 벡터 DB: **Qdrant 로컬 모드** (`langchain-qdrant`, `path="data/qdrant"`). Chroma, FAISS를 쓰지 않는다.
- 체인: LangChain LCEL
- API: FastAPI / 화면: Streamlit
- 설정값(모델 이름, 경로, k 등)은 코드에 박지 않고 `.env` → `rag/config.py`에서 읽는다.
- API 키는 `.env`에만 둔다. 코드나 출력에 키를 쓰지 않는다.

## 폴더 구조

```txt
rag_review/
├── data/helpdesk_faq.md    ← 실습 문서 (수정하지 않는다)
├── data/qdrant/            ← 벡터 DB (실행하면 생긴다)
├── rag/                    ← RAG 부품 (config, llm, loader, splitter, store, chain)
├── practice/               ← 단계별 확인 스크립트 (s0_..., s1_... )
├── api/                    ← FastAPI 서버
└── app_ui.py               ← Streamlit 화면
```

- 확인 스크립트는 `uv run python -m practice.파일이름`으로 실행한다.

## 코드 스타일 (내가 정한다)
<!-- TODO: 내가 원하는 규칙을 적는다. 예: 주석은 한국어로, 함수마다 docstring 한 줄, 한 파일은 100줄 이내 ... -->
- 디버깅이 쉽도록 클래스나 함수마다 docstring으로 간략한 설명과 특히 입력 arguments와 출력 return의 타입을 설명한다.
- 코드를 직관적으로 이해하기 쉽게 추상화해서 작성한다 

## 확인 방식 (내가 정한다)
<!-- TODO: 결과를 어떻게 보고 싶은지 적는다. 예: 스크립트는 중간 결과를 print로 보여 준다, 검색 결과는 FAQ 번호와 점수를 함께 출력한다 ... -->
### 개발 모드 및 로그 출력
- `main()` 함수에서 `argparse`를 이용하여 `--dev` 인자를 제공한다.
- `--dev` 실행 여부에 따라 애플리케이션 전체의 로그 출력 수준을 설정한다.
- 모든 클래스와 함수에서는 Python 표준 `logging` 모듈을 사용한다.
- 각 모듈은 `logging.getLogger(__name__)`으로 자체 Logger를 생성한다.
- 각 클래스와 함수에 `dev` 인자를 개별적으로 전달하지 않는다.
- `dev` 모드는 기존 로직에 영향을 주지 않고 로그 출력 수준만 변경한다.
### 로그 출력 정책
| 로그 레벨 | 사용 목적 |
|---|---|
| DEBUG | 함수 진입 및 종료, 중간 처리 결과, 변수 상태 |
| INFO | 작업 단계 시작 및 완료, 주요 결과 |
| WARNING | 복구 가능한 오류, 예상하지 못한 상황 |
| ERROR | 작업 실패 및 처리할 수 없는 오류 |
### 출력 규칙
- `python main.py --dev` 실행 시 DEBUG 이상의 모든 로그를 CLI에 출력한다.
- 모든 로그에는 발생 시간, 로그 레벨, 모듈 이름을 표시한다.
- 주요 처리 단계마다 시작, 완료, 실패 로그를 남긴다.
- 향후 CLI 출력과 파일 로그를 분리할 수 있도록 로그 설정을 독립적인 함수로 관리한다.