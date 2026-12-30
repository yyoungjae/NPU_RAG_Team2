# NPU_RAG_Team2
전세계약 전 확인 AI도우미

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

프런트엔드는 `frontend/`, 백엔드는 `app/`, 색인·평가 스크립트는 `scripts/`에 만들 예정입니다. 자세한 내용은 [PRD](tasks/prd-jeonse-rag.md)와 [작업 목록](tasks/tasks-prd-jeonse-rag.md)을 참고하세요.

## 환경 세팅

Windows PowerShell 기준입니다. **(준비 중)** 표시가 있는 단계는 필요한 파일이 아직 저장소에 없으므로, 해당 작업이 끝난 뒤 진행하세요.

### 1. 프로그램 설치

| 프로그램 | 버전 | 확인 명령 |
| :-- | :-- | :-- |
| Git | 최신 버전 | `git --version` |
| uv | 최신 버전 | `uv --version` |
| Node.js (npm 포함) | 최신 LTS | `node --version` |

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

규칙 문서(`rules/`)와 `.gitignore`가 `main`에 합쳐지기 전이라면 다음 브랜치로 이동합니다.

```powershell
git switch docs/3-file-system
```

### 3. Python 가상환경과 패키지

```powershell
uv sync
```

`.venv` 가상환경을 만들고 `uv.lock`에 적힌 버전으로 패키지를 설치합니다. Python 3.13이 없으면 uv가 내려받습니다. `git pull` 후 `pyproject.toml`이나 `uv.lock`이 바뀌었으면 다시 실행합니다.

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

API 키 없이 문서가 제대로 읽히는지만 확인하려면 다음 명령을 실행합니다.

```powershell
uv run python -m scripts.ingest --dry-run
```

### 6. 프런트엔드 패키지 (준비 중: 작업 6.1)

```powershell
npm --prefix frontend install
```

### 7. 확인

`.env`와 `data/`를 추가한 뒤 `git status`를 실행해, 두 항목이 목록에 **나오지 않는지** 확인합니다.
