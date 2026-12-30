# NPU_RAG_Team2
전세계약 전 확인 AI도우미

전세 계약을 처음 준비하는 예비 임차인이 권리관계와 보증금 보호 절차를 공식 안내서와 법령에서 찾아, 근거와 함께 확인하도록 돕는 서비스입니다.

- **근거 기반 답변:** 안내서 쪽수와 법령 조문을 함께 표시
- **쉬운 안내:** 할 일 순서, 용어 풀이, 조문 전체 보기, 원문 링크 제공
- **확인 필요 안내:** 자료에 근거가 없으면 추측하지 않고 알림

> 이 서비스는 안내서와 법령을 바탕으로 한 정보 제공용이며, 법률 자문이 아닙니다.

**팀원:** 양영재, 박상민, 김종명

## 기술 스택

| 구분 | 사용 기술 | 역할 |
| :-- | :-- | :-- |
| 프런트엔드 | React + Vite | 질문 입력, 답변과 근거 표시 |
| 백엔드 | Python 3.13, FastAPI, Uvicorn, Pydantic | 질의 API, 요청·응답 검증 |
| 벡터 DB | Chroma | 안내서와 법령 청크 저장·검색 |
| 임베딩 모델 | `furiosa-ai/Qwen3-Embedding-8B` | 문서와 질문을 벡터로 변환 |
| 생성 모델 | `furiosa-ai/Qwen3-30B-A3B-FP8` | 검색된 근거로 답변 생성 |
| 추론 환경 | Furiosa RNGD (NPU), OpenAI 호환 API | 모델 실행 |
| 패키지 관리 | uv | Python 버전, 가상환경, 패키지 관리 |
| 테스트 | pytest | 백엔드 자동 테스트 |

**질문 처리 흐름:** 화면(React) → FastAPI → Chroma에서 근거 검색 → RNGD에서 답변 생성 → 답변과 출처 표시

프런트엔드는 `frontend/`, 백엔드는 `app/`, 색인·평가 스크립트는 `scripts/`에 있습니다. 자세한 내용은 [PRD](tasks/prd-jeonse-rag.md)와 [작업 목록](tasks/tasks-prd-jeonse-rag.md)을 참고하세요.

## 환경 세팅

Windows PowerShell 기준이며, 모든 명령은 저장소 폴더에서 실행합니다. 처음이라면 1번부터 8번까지 순서대로 진행하세요.

### 1. 프로그램 설치

| 프로그램 | 버전 | 확인 명령 |
| :-- | :-- | :-- |
| Git | 최신 버전 | `git --version` |
| uv | 최신 버전 | `uv --version` |
| Node.js (npm 포함) | 최신 LTS (22.12 이상) | `node --version` |

uv가 없으면 아래 명령으로 설치하고 터미널을 다시 엽니다. Python은 따로 설치하지 않아도 됩니다.

```powershell
winget install --id=astral-sh.uv -e
```

### 2. 저장소 받기

OneDrive로 동기화되지 않는 폴더(예: `C:\dev`)에 받는 것을 권장합니다. 패키지와 벡터 DB 파일이 동기화되면 느려지거나 파일이 잠길 수 있습니다.

```powershell
git clone https://github.com/yyoungjae/NPU_RAG_Team2
cd NPU_RAG_Team2
```

질의 API와 화면 연결이 `main`에 합쳐지기 전이라면 다음 브랜치로 이동합니다.

```powershell
git switch feature/jeonse-rag
```

### 3. Python 가상환경과 패키지

```powershell
uv sync
```

`.venv` 가상환경을 만들고 `uv.lock`에 적힌 버전으로 패키지를 설치합니다. Python 3.13이 없으면 uv가 내려받습니다. `git pull` 후 `pyproject.toml`이나 `uv.lock`이 바뀌었으면 다시 실행합니다.

`failed to hardlink file` 오류로 설치가 실패하면 저장소나 uv 캐시가 OneDrive와 엮인 것입니다. 같은 터미널에서 아래처럼 복사 방식으로 설치합니다. 이후 `uv run`에서 같은 오류가 나올 때도 첫 줄을 먼저 실행합니다.

```powershell
$env:UV_LINK_MODE = "copy"
uv sync
```

가상환경을 직접 켤 필요 없이 명령 앞에 `uv run`을 붙여 실행합니다.

```powershell
uv run python --version
```

패키지를 추가할 때는 `pip install` 대신 `uv add 패키지명`을 쓰고, 바뀐 `pyproject.toml`과 `uv.lock`을 함께 커밋합니다.

### 4. 환경 변수

```powershell
Copy-Item .env.example .env
```

`.env`를 열어 값을 채웁니다.

| 변수 | 값 |
| :-- | :-- |
| `RNGD_BASE_URL` | `https://endpoint.access.furiosa.dev/v1` |
| `RNGD_API_KEY` | 발급받은 API 키 |
| `RNGD_MODEL` | `furiosa-ai/Qwen3-30B-A3B-FP8` |

API 키는 코드, 커밋, 단체 채팅방에 올리지 않습니다.

### 5. 원문 문서

프로젝트 루트에 `data/` 폴더를 만들고 아래 문서를 넣습니다. 원문은 재배포하지 않으므로 Git에 올리지 않습니다.

| 문서 | 기준 |
| :-- | :-- |
| 국토교통부 「전세사기 피해예방 종합안내서(체크리스트 포함)」 | 발행일 2025.8.5., 파일 이름 `전세사기 피해예방 종합안내서(체크리스트 포함).pdf` |
| 주택임대차보호법 전문 (국가법령정보센터) | 시행 2026.1.2., 법률 제21065호. 파일 이름 `주택임대차보호법(법률)(제21065호)(20260102).pdf` |

#### 추가 자료 (선택)

`data/extra/` 폴더에 PDF를 넣으면 함께 색인합니다. 파일 이름은 자유이고, 종류는 내용을 보고 구분합니다.

| 종류 | 받는 곳 |
| :-- | :-- |
| 법령 전문, 법령집 | 국가법령정보센터 (law.go.kr) |
| 판례 | 국가법령정보센터 (law.go.kr) |
| 생활법령 해설 | 찾기 쉬운 생활법령 (easylaw.go.kr) |

- `data/extra/`의 법령집에 주택임대차보호법이 들어 있으면 위의 단독 법령 파일은 없어도 됩니다. 둘 다 있으면 단독 파일을 씁니다.
- 주제와 관계없는 법령이 섞인 큰 법령집은 검색을 흐릴 수 있으니 필요한 법령만 따로 받아 넣습니다.
- 지원하지 않는 형식의 PDF가 있으면 파일 이름을 알려 주고 멈춥니다.

발표와 평가에는 아래 자료를 함께 색인했습니다(전체 청크 835개). 추가 자료가 없으면 일부 질문의 검색 결과가 달라질 수 있습니다.

- **생활법령:** 찾기 쉬운 생활법령 「주택임대차」
- **법령:** 주택임대차보호법 시행령, 공인중개사법, 주민등록법, 부동산 거래신고 등에 관한 법률, 확정일자·임차권등기명령 관련 규칙 등
- **판례(대법원):** 97다43468, 95다30338, 99다9981, 98다28879

API 키 없이 문서가 제대로 읽히는지만 확인하려면 다음 명령을 실행합니다.

```powershell
uv run python -m scripts.ingest --dry-run
```

### 6. 색인

문서를 나누어 벡터 DB(`chroma_db/`)에 저장합니다. 임베딩에 NPU를 쓰므로 4번의 `.env`가 필요합니다. 문서나 분할 설정이 바뀌었을 때만 다시 실행합니다.

```powershell
uv run python -m scripts.ingest
```

> **주의:** 색인은 지금 `data/`에 있는 문서에 맞춰집니다. 추가 자료가 든 `chroma_db/`를 팀원에게 받았는데 내 PC에 `data/extra/`가 없다면 이 명령을 실행하지 마세요. 추가 자료가 색인에서 지워집니다.

팀원에게 `chroma_db/` 폴더를 받았다면 프로젝트 루트에 넣고 이 단계를 건너뜁니다. `chroma_db/chroma.sqlite3` 파일이 바로 보여야 합니다.

### 7. 프런트엔드 패키지

```powershell
npm --prefix frontend ci
```

### 8. 확인

`.env`와 `data/`, `chroma_db/`를 추가한 뒤 `git status`를 실행해, 이 항목들이 목록에 **나오지 않는지** 확인합니다.

## 실행

터미널을 두 개 열고 각각 저장소 폴더에서 실행합니다. 끝낼 때는 각 터미널에서 `Ctrl+C`를 누릅니다.

**터미널 1: 백엔드**

```powershell
uv run uvicorn app.main:app
```

브라우저에서 http://127.0.0.1:8000/health 를 열어 `"index_ready":true`가 나오는지 확인합니다. `false`면 6번 색인을 확인하세요.

**터미널 2: 화면**

```powershell
npm --prefix frontend run dev
```

http://localhost:5173 을 열고 "전입신고와 주택 인도를 마치면 대항력은 언제부터 생기나요?"를 입력합니다. 답변과 함께 주택임대차보호법 제3조 같은 출처가 나오면 정상입니다.

지도, 위험도, 매물 비교, 문서 업로드, 샘플 대화는 예시 데이터로 만든 것이라 꺼 두었습니다. `frontend/src/features.js`에서 켤 수 있습니다.

### 문제가 생기면

| 증상 | 확인할 것 |
| :-- | :-- |
| 화면에 서버에 연결할 수 없다고 나옴 | 터미널 1의 백엔드가 켜져 있는지, 8000번 포트를 쓰는지 |
| 검색할 문서가 준비되지 않았다고 나옴 | 프로젝트 루트에 `chroma_db/`가 있는지. 없으면 6번 실행 |
| AI 서버와 통신하지 못했다고 나옴 | `uv run python -m scripts.check_npu`로 `.env` 값과 모델 연결 확인 |

## 테스트와 평가

| 목적 | 명령 | NPU 사용 |
| :-- | :-- | :-- |
| 자동 테스트 | `uv run python -m pytest` | 아니요 |
| 검색 결과 확인 | `uv run python -m scripts.check_retrieval` | 예 |
| 테스트 질문을 3회씩 실행 | `uv run python -m scripts.evaluate --repeat 3` | 예 |

평가를 실행하면 `results/`에 답변·출처·시간을 담은 `evaluation-날짜-시각.json`과, 사람이 정답 여부를 적는 같은 이름의 `.md`가 생깁니다.
