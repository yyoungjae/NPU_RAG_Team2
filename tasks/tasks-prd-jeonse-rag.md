# 작업 목록: 전세 계약 전 확인 AI 도우미

기준 PRD: `tasks/prd-jeonse-rag.md`

`[사람]`이 붙은 작업은 팀원이 직접 한다. 모든 명령은 프로젝트 루트에서 실행한다. Python 명령은 `uv run`으로 실행하므로 가상환경을 따로 켜지 않는다. 다른 폴더에서 실행할 때는 따로 적었다.

## 관련 파일

작업하면서 실제로 만들거나 바꾼 파일에 맞게 고친다.

**백엔드**
- `pyproject.toml` - Python 버전 범위와 패키지 목록
- `uv.lock` - 설치할 패키지의 정확한 버전. 직접 고치지 않고 Git에 올린다
- `.python-version` - uv가 사용할 Python 버전(3.13)
- `.env.example` - 환경 변수 이름만 기록
- `README.md` - 설치, 색인, 실행, 테스트 방법
- `app/main.py` - FastAPI 앱, 라우터 등록, 오류 형식 변환
- `app/config.py` - 환경 변수와 공통 설정(컬렉션 이름, 거리 설정, 기준 법령 이름)
- `app/schemas.py` - 요청·응답 모델
- `app/errors.py` - 오류별 상태 코드와 공통 오류 형식
- `app/routers/ask.py` - 질의 API
- `app/rag/clients.py` - 임베딩·LLM 클라이언트, NPU 오류 변환
- `app/rag/retriever.py` - 색인 준비 여부 확인, 출처 위치 표시, 자료별 벡터·키워드 검색, 해설을 단서로 한 안내서 검색
- `app/rag/pipeline.py` - 검색부터 답변까지의 순서, 시간 측정과 기록
- `app/rag/generator.py` - 프롬프트, 답변과 할 일 생성, 출처 정리, 근거 없음 처리
- `app/rag/glossary.py` - 어려운 용어의 쉬운 설명
- `app/metrics.py` - 측정 기록 저장

**스크립트**
- `scripts/check_npu.py` - 모델 목록과 실제 호출 확인
- `scripts/ingest.py` - 문서 추출·분할·색인
- `scripts/check_retrieval.py` - 검색 결과만 확인
- `scripts/evaluate.py` - 테스트 질문 반복 실행, 결과와 판정표 저장

**프런트엔드**
- `frontend/package.json`, `frontend/package-lock.json` - 실행 명령, 패키지 목록과 정확한 버전
- `frontend/index.html` - 브라우저가 처음 여는 페이지
- `frontend/src/main.jsx` - React 시작 파일
- `frontend/vite.config.js` - 개발 서버와 `/api` 프록시
- `frontend/src/api.js` - 백엔드 호출
- `frontend/src/mockApi.js` - 백엔드 준비 전에 쓰는 Mock 응답(`npm --prefix frontend run dev:mock`)
- `frontend/src/App.jsx` - 전체 틀과 화면 전환
- `frontend/src/hooks/` - 질문 전송과 대화 상태(`useChat.js`), 화면 데이터 조회(`useFeatureData.js`)
- `frontend/src/views/` - 화면 5개(워크스페이스, 챗봇, 지도, 위험도, 매물 비교)
- `frontend/src/components/` - 화면을 이루는 부품
- `frontend/src/utils/errors.js` - 오류 코드별 안내 문구
- `frontend/src/utils/source.js` - 근거의 조문·쪽수 표시 문구
- `frontend/src/features.js` - 문서 업로드, 지도, 위험도, 비교, 샘플 대화를 켜고 끄는 설정(현재 모두 꺼짐)
- `frontend/src/featureApi.js` - 백엔드가 없는 기능의 창구. 지금은 Mock 데이터를 돌려준다
- `frontend/src/mocks/` - 화면용 Mock 데이터
- `frontend/src/styles/` - CSS. 색상은 `tokens.css`
- `frontend/src/assets/` - 매물 예시 사진

**테스트와 기록**
- `tests/` - 자동 테스트. NPU API는 모의 객체로 대체한다
- `tests/questions.json` - 테스트 질문 Q1~Q5와 기대 근거
- `results/` - 검색 확인, 평가 결과(`evaluation-*.json`)와 판정표(`evaluation-*.md`), 측정 기록
- `docs/troubleshooting.md` - 문제·원인·시도한 방법·개선 결과

## 실행 명령

- 가상환경 생성과 패키지 설치: `uv sync`
- 패키지 추가: `uv add 패키지명` (개발용은 `uv add --dev 패키지명`)
- 색인: `uv run python -m scripts.ingest`
- 추출·분할만 확인: `uv run python -m scripts.ingest --dry-run`
- 서버: `uv run uvicorn app.main:app --reload`
- 화면: `npm --prefix frontend run dev`
- 테스트: `uv run python -m pytest`

## 작업

- [x] 0.0 기능 브랜치 생성
  - [x] 0.1 `git checkout -b feature/jeonse-rag` 실행. 규칙 문서와 `.gitignore`, uv 변경이 있는 `docs/uv-setup`에서 만든다
    - 검증: `git branch --show-current`가 `feature/jeonse-rag`를 출력하고, `rules/`와 `.gitignore`가 있다

- [x] 1.0 프로젝트 설정과 NPU 연결 확인
  - [x] 1.1 `.gitignore`에 `node_modules/`, `frontend/dist/`, `results/requests.jsonl` 추가. 키와 원문을 넣기 전에 끝낸다
    - 검증: `git check-ignore .env data/a.pdf chroma_db/a frontend/node_modules/a frontend/dist/a results/requests.jsonl`이 6개 경로를 모두 출력한다
  - [x] 1.2 uv로 Python 3.13 환경 구성. `pyproject.toml`, `uv.lock`, `.python-version`을 만든다
    - 검증: `uv sync --locked`가 성공하고 `uv run python -c "import fastapi, chromadb, langchain_openai"`가 오류 없이 끝난다. `uv run python --version`이 3.13을 출력한다
  - [x] 1.3 환경 변수 설정(`app/config.py`)과 `.env.example` 작성 (FR-5)
    - 검증: 자동 테스트에서 `RNGD_API_KEY`가 없을 때 빠진 변수 이름을 알려 주고, 키 값은 출력하지 않는다
  - [x] 1.4 `GET /health` 작성. 색인이 없으면 `index_ready`가 `false`다 (FR-5)
    - 검증: 서버 실행 후 `curl.exe http://127.0.0.1:8000/health`가 `200`과 `"index_ready": false`를 반환한다
  - [x] 1.5 `[사람]` `.env.example`을 `.env`로 복사하고 API 키 입력. 키는 대화나 코드에 적지 않는다
    - 검증: `git status`에 `.env`가 나오지 않는다
  - [x] 1.6 모델 확인 스크립트(`scripts/check_npu.py`) 작성. 모델 목록을 조회하고 생성과 임베딩을 한 번씩 호출한다 (FR-2, PRD O-2)
    - 검증: `uv run python -m scripts.check_npu`가 두 모델 ID의 유무, 생성 응답, 임베딩 차원을 출력한다. 모델이 없으면 멈추고 팀이 다시 정한다

- [x] 2.0 문서 전처리와 색인
  - [x] 2.1 `[사람]` 안내서 PDF와 주택임대차보호법 전문을 `data/`에 넣기 (PRD O-6)
    - 검증: `data/전세사기 피해예방 종합안내서(체크리스트 포함).pdf`와 법령 파일이 있고, 발행일(2025.8.5.)과 시행일(2026.1.2.)이 PRD와 같다. `git status`에 나오지 않는다
  - [x] 2.2 안내서를 쪽 단위로 추출하고 비어 있는 쪽의 목록 출력 (FR-1)
    - 검증: 추출한 쪽이 116개이고, 비어 있는 쪽 번호가 출력된다. 두세 쪽을 PDF에서 열어 실제로 이미지인지 확인한다
  - [x] 2.3 PDF 쪽 순서와 인쇄 쪽번호 연결 (FR-1, FR-3)
    - 검증: 인쇄 21쪽과 22쪽을 포함해 앞·중간·뒤의 5쪽 이상을 PDF와 직접 대조한다. 21쪽과 22쪽은 자동 테스트로도 확인한다
  - [x] 2.4 안내서 쪽별 텍스트를 청크로 분할하고 문서명, PDF 쪽 순서, 인쇄 쪽번호를 붙이기 (FR-1)
    - 검증: 자동 테스트에서 모든 청크에 메타데이터 3개가 있고(체크리스트는 인쇄 쪽번호 없이 문서명으로 구분), 한 청크가 두 쪽에 걸치지 않는다
  - [x] 2.5 법령을 조문 단위로 분할하고 법령명, 조문 번호, 시행일을 붙이기 (FR-1)
    - 검증: 자동 테스트에서 `제3조`와 `제3조의2`가 서로 다른 조문으로 나뉘고, 본문에 다른 조문을 언급한 부분에서 잘리지 않는다
  - [x] 2.6 임베딩 클라이언트 작성. `check_embedding_ctx_length=False`를 설정한다 (FR-1)
    - 검증: 자동 테스트로 설정값을 확인하고, 실제 호출에서 문장 2개의 벡터 차원이 같다
  - [x] 2.7 Chroma 저장 작성. 코사인 거리를 쓰고, 청크마다 고정 ID를 부여하며, 원문에서 사라진 이전 청크는 지운다 (FR-1)
    - 검증: `uv run python -m scripts.ingest`를 두 번 실행한 뒤 청크 수가 같다. 두 실행의 청크 수를 출력으로 확인한다
  - [x] 2.8 `data/extra/`의 추가 법령·법령집·판례·생활법령 PDF도 색인할 수 있게 확장 (FR-1, PRD O-8)
    - 검증: `tests/test_extra_sources.py`에서 종류별 분할과 메타데이터, 겹치지 않는 ID, 중복·미지원 파일 처리를 확인한다. `uv run python -m scripts.ingest --dry-run`이 문서별 청크 수를 출력한다
    - 실행하지 못함: 추가 자료를 포함한 실제 RNGD 색인. 작업한 PC에 API 키가 없어 모의 임베딩으로 저장만 확인했다

- [x] 3.0 검색 구현과 검증
  - [x] 3.1 검색 함수(`app/rag/retriever.py`) 작성. 색인과 같은 임베딩 모델, 컬렉션 이름, 거리 설정을 `app/config.py`에서 가져온다. 기준 법령·안내서·그 밖의 법령·판례와 생활법령에서 따로 뽑고, 벡터 순위와 키워드 순위를 합친다 (FR-2)
    - 검증: 질문 하나를 검색하면 청크 본문, 메타데이터, 거리가 반환된다
  - [x] 3.2 색인이 없거나 비어 있을 때 전용 오류 발생 (FR-5)
    - 검증: 자동 테스트에서 빈 Chroma 폴더로 검색하면 색인 누락 오류가 발생한다
  - [x] 3.3 `[사람]` Q4, Q5의 기대 답변과 근거 위치를 원문과 대조해 PRD 9장에 확정 (PRD O-3)
    - 검증: PRD 9장의 Q4, Q5에서 "원문 확인 필요"가 없어진다
  - [x] 3.4 `tests/questions.json`과 검색 확인 스크립트(`scripts/check_retrieval.py`) 작성 (FR-2)
    - 검증: `uv run python -m scripts.check_retrieval`이 Q1~Q5별 검색 순위, 쪽·조문, 거리와 기대 근거 포함 여부를 출력하고 `results/retrieval.json`에 저장한다
  - [x] 3.5 검색 결과를 보고 청크 크기와 검색할 청크 수 확정 (FR-2, PRD O-4)
    - 검증: Q1은 안내서 22쪽과 법령 제3조, Q2는 안내서 21쪽이 검색 결과에 포함된다. Q4, Q5도 3.3에서 확정한 근거로 확인한다. 정한 값과 이유를 `docs/troubleshooting.md`에 적는다

- [x] 4.0 답변 생성과 근거 표시
  - [x] 4.1 LLM 클라이언트와 시간 제한 작성. 인증·연결 오류와 시간 초과를 구분한다 (FR-2, FR-5)
    - 검증: 자동 테스트에서 두 오류가 서로 다른 예외로 바뀐다. 실제 호출 시간을 재서 시간 제한 값을 정하고 PRD O-5에 적는다
  - [x] 4.2 프롬프트와 답변 생성 작성. 검색된 청크에 번호를 붙이고, 그 내용만 근거로 인용 번호와 함께 답하게 한다 (FR-2)
    - 검증: 실제 호출에서 Q1 답변이 "다음 날 오전 0시"를 말하고 인용 번호를 포함한다. 모델의 사고 과정이 답변에 섞이지 않는다
  - [x] 4.3 인용 번호를 청크 메타데이터와 연결해 출처 목록 만들기 (FR-3)
    - 검증: 자동 테스트에서 안내서는 문서명과 인쇄 쪽번호(체크리스트는 문서명만), 법령은 법령명과 조문이 나온다. 추가 자료의 판례(`case`)와 생활법령(`easylaw`)도 FR-3대로 나온다. 검색 결과에 없는 번호는 출처와 답변에서 모두 빠진다
  - [x] 4.4 근거 없음 처리. 검색 결과가 없거나, 모델이 근거 부족으로 판단하거나, 유효한 인용이 없으면 "확인 필요" 안내로 바꾼다 (FR-4)
    - 검증: 자동 테스트에서 세 경우 모두 `grounded`가 `false`이고 출처가 비어 있다. 실제 호출에서 Q3 답변에 금액이 없고 "확인 필요"가 있다
  - [x] 4.5 안내서와 법령이 다를 때 법령을 우선하고 차이를 밝히도록 프롬프트 보완 (FR-2)
    - 검증: 실제 호출에서 Q4 답변이 제3조의2제2항을 근거로 들고, 안내서 22쪽의 표기와 다르다는 점을 말한다. 틀리면 검색 결과부터 확인한다

- [x] 5.0 FastAPI 질의 API와 측정 기록
  - [x] 5.1 요청·응답 모델(`app/schemas.py`) 작성. 질문은 공백 제거 후 1~500자다 (FR-2, FR-5)
    - 검증: 자동 테스트에서 공백만 있는 질문과 501자 질문은 거부되고, 500자 질문은 통과한다
  - [x] 5.2 `POST /api/ask` 작성. 엔드포인트는 `def`로 선언한다. 질문 임베딩에도 짧은 시간 제한과 `convert_npu_errors()`를 적용한다 (FR-2, FR-3, FR-4)
    - 검증: 자동 테스트에서 근거 있음과 근거 없음 응답이 PRD 6장의 형식과 같다
  - [x] 5.3 오류를 공통 형식으로 변환. FastAPI 기본 검증 오류도 포함한다 (FR-5)
    - 검증: 자동 테스트에서 빈 질문 `422`, 색인 누락 `503`, NPU 오류 `502`, 시간 초과 `504`와 각 오류 코드가 나온다. 응답에 키와 내부 오류 내용이 없다
  - [x] 5.4 측정 기록(`app/metrics.py`) 작성. 실행 시각, 모델 ID, 검색·생성·전체 시간, 성공 여부, 출처를 `results/requests.jsonl`에 한 줄씩 남긴다 (FR-6)
    - 검증: 자동 테스트에서 성공과 NPU 실패 요청이 모두 기록되고, 기록에 질문 원문이 없다. 테스트 기록은 임시 폴더에 저장한다
  - [x] 5.5 실제 NPU로 API 전체 흐름 확인 (FR-2, FR-6)
    - 검증: 서버 실행 후 `http://127.0.0.1:8000/docs`에서 Q1을 보내면 답변과 출처가 나오고, `results/requests.jsonl`에 한 줄이 추가된다

- [x] 6.0 별도 프런트엔드 화면
  - [x] 6.1 `frontend/`에 React + Vite 앱을 만들고 `/api`를 FastAPI로 넘기는 프록시 설정 (FR-7)
    - 검증: 서버와 화면을 함께 실행하고, 브라우저에서 화면 주소의 `/api/ask`로 보낸 요청이 FastAPI에 도착한다
  - [x] 6.2 질문 입력과 로딩 상태 작성. 빈 입력과 로딩 중에는 버튼을 비활성화한다 (FR-7)
    - 검증: 브라우저에서 빈 입력일 때 버튼이 눌리지 않고, 질문을 보내면 진행 표시가 나온다
  - [x] 6.3 답변과 근거 표시 작성. 텍스트로만 넣고 `dangerouslySetInnerHTML`은 쓰지 않는다 (FR-3, FR-7)
    - 검증: 브라우저에서 Q1의 답변, 인용 번호, 안내서 쪽수, 법령 조문, 원문 일부가 보인다
    - 확인: 실제 API 응답으로 브라우저에서 확인했다 (2026-12-30)
  - [x] 6.4 근거 없음 상태 작성 (FR-4, FR-7)
    - 검증: 브라우저에서 Q3을 보내면 일반 답변과 다른 모양으로 "확인 필요"가 나오고 근거 영역이 없다
    - 확인: 실제 API 응답으로 브라우저에서 확인했다 (2026-12-30)
  - [x] 6.5 오류 상태 작성. 오류 코드별 문구를 보여 주고 입력한 질문은 유지한다. 서버가 꺼진 경우도 안내한다 (FR-5, FR-7)
    - 검증: 색인 폴더 이름을 잠시 바꾼 경우와 서버를 끈 경우에 서로 다른 문구가 나온다. 나머지 오류 코드는 응답을 바꿔 확인한다. 확인 후 폴더 이름을 되돌린다
    - 확인: 폴더 이름을 바꾸는 대신 색인이 없는 경로로 서버를 띄워 확인했다
  - [x] 6.6 법률 자문이 아니라는 문구를 모든 상태에 표시 (FR-8)
    - 검증: 질문 전, 답변 후, 근거 없음, 오류 화면에서 모두 PRD FR-8의 문구가 보인다
  - [x] 6.7 빌드와 키 노출 확인 (FR-7)
    - 검증: `npm --prefix frontend run build`가 성공하고, `frontend/src`와 `frontend/dist`에서 `RNGD_API_KEY`가 검색되지 않는다

- [x] 6.8 할 일 안내와 용어 풀이 (6.0 완료 후 추가)
  - 검증: 근거가 맞지 않거나 행동이 아닌 할 일은 빠지고, 할 일 생성이 실패해도 답변은 나온다. 실제 NPU로 Q1~Q5를 3회씩 실행해 기존 답변이 나빠지지 않는지 확인한다
  - 확인: 용어 설명 문구(`app/rag/glossary.py`)는 `[사람]`이 원문과 대조해야 한다

- [ ] 7.0 평가와 README
  - [x] 7.1 평가 스크립트(`scripts/evaluate.py`) 작성. 질문별 반복 횟수를 옵션으로 받는다 (FR-6)
    - 검증: 자동 테스트에서 모의 응답으로 질문 번호, 답변, 출처, 시간, 성공 여부, 반복 횟수가 저장된다. 모의 결과는 `results/`에 남기지 않는다
  - [x] 7.2 실제 NPU로 Q1~Q5를 각각 3회 실행 (FR-6)
    - 검증: `results/`의 평가 파일에 15건이 있고, 실패한 호출도 포함된다. 근거가 있는 답변의 출처는 모두 검색 결과에 들어 있다
  - [ ] 7.3 `[사람]` 답변을 원문과 대조해 정답 여부 판정 (PRD 9장)
    - 검증: 평가 결과에 질문별 판정과 판정자가 적혀 있다. 5개 중 4개 이상이 맞고 Q3은 반드시 통과한다. 미달이면 검색 결과부터 확인한다
  - [x] 7.4 README에 준비물, 설치, `.env` 설정, 문서 준비, 색인, 서버와 화면 실행 순서 작성 (FR-1, FR-7)
    - 검증: 적힌 명령을 순서대로 실행해 화면에서 Q1 답변을 확인한다
  - [ ] 7.5 `[사람]` 작업에 참여하지 않은 팀원이 자신의 PC에서 README대로 실행
    - 검증: 추가 설명 없이 Q1 답변까지 확인한다. 막힌 부분은 README에 반영한다

## 요구사항 연결

| 요구사항 | 작업 |
| :-- | :-- |
| FR-1 문서 색인 | 2.2, 2.3, 2.4, 2.5, 2.6, 2.7, 2.8, 7.4 |
| FR-2 질의응답 | 1.6, 3.1, 3.4, 3.5, 4.1, 4.2, 4.5, 5.1, 5.2, 5.5 |
| FR-3 근거 표시 | 2.3, 4.3, 5.2, 6.3 |
| FR-4 근거 없음 안내 | 4.4, 5.2, 6.4 |
| FR-5 오류 처리 | 1.3, 1.4, 3.2, 4.1, 5.1, 5.3, 6.5 |
| FR-6 측정 기록 | 5.4, 5.5, 7.1, 7.2 |
| FR-7 질문 화면 | 6.1, 6.2, 6.3, 6.4, 6.5, 6.7, 7.4 |
| FR-8 법률 자문 아님 안내 | 6.6 |

## 미해결 사항 연결

| PRD 항목 | 해결하는 작업 |
| :-- | :-- |
| O-2 모델 사용 가능 여부 | 1.6 |
| O-3 Q4, Q5 기대 답변 | 3.3 |
| O-4 검색 청크 수와 근거 부족 기준 | 3.5, 4.4 |
| O-5 시간 초과 기준 | 4.1 |
| O-6 원문 파일 | 2.1 |
| O-7 특별법 시행규칙 추가 여부 | **[팀 상의 필요]** 결정 전까지 색인에서 제외 |
| O-8 추가 자료 범위 | 2.8(색인 지원), 3.5(검색 영향 확인). 범위는 **[팀 상의 필요]** |
