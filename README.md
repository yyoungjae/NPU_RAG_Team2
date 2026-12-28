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
| 테스트 | pytest | 백엔드 자동 테스트 |

**질문 처리 흐름:** 화면(React) → FastAPI → Chroma에서 근거 검색 → RNGD에서 답변 생성 → 답변과 출처 표시

프런트엔드는 `frontend/`, 백엔드는 `app/`, 색인·평가 스크립트는 `scripts/`에 만들 예정입니다. 자세한 내용은 [PRD](tasks/prd-jeonse-rag.md)와 [작업 목록](tasks/tasks-prd-jeonse-rag.md)을 참고하세요.

## 환경 세팅

Windows PowerShell 기준입니다. **(준비 중)** 표시가 있는 단계는 필요한 파일이 아직 저장소에 없으므로, 해당 작업이 끝난 뒤 진행하세요.

### 1. 프로그램 설치

| 프로그램 | 버전 | 확인 명령 |
| :-- | :-- | :-- |
| Git | 최신 버전 | `git --version` |
| Python | 3.13 | `py -3.13 --version` |
| Node.js (npm 포함) | 최신 LTS | `node --version` |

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

### 3. Python 가상환경

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
```

프롬프트 앞에 `(.venv)`가 보이면 켜진 것입니다. 스크립트 실행이 차단되면 아래 명령을 실행한 뒤 다시 켭니다. 현재 터미널에만 적용됩니다.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

### 4. Python 패키지 (준비 중: 작업 1.2)

```powershell
python -m pip install -r requirements.txt
```

### 5. 환경 변수 (준비 중: 작업 1.3)

```powershell
Copy-Item .env.example .env
```

`.env`를 열어 값을 채웁니다.

| 변수 | 값 |
| :-- | :-- |
| `RNGD_BASE_URL` | `https://endpoint.access.furiosa.dev/v1` |
| `RNGD_API_KEY` | 발급받은 API 키 |
| `RNGD_MODEL` | `furiosa-ai/Qwen3-30B-A3B-FP8` (작업 1.6에서 사용 가능 여부 확인) |

API 키는 코드, 커밋, 단체 채팅방에 올리지 않습니다.

### 6. 원문 문서

프로젝트 루트에 `data/` 폴더를 만들고 아래 문서를 넣습니다. 원문은 재배포하지 않으므로 Git에 올리지 않습니다.

| 문서 | 기준 |
| :-- | :-- |
| 국토교통부 「전세사기 피해예방 종합안내서(체크리스트 포함)」 | 발행일 2025.8.5., 파일 이름 `전세사기_피해예방_종합안내서.pdf` |
| 주택임대차보호법 전문 (국가법령정보센터) | 시행 2026.1.2., 법률 제21065호. 파일 형식과 이름은 작업 2.1에서 확정 |

### 7. 프런트엔드 패키지 (준비 중: 작업 6.1)

```powershell
npm --prefix frontend install
```

### 8. 확인

`.env`와 `data/`를 추가한 뒤 `git status`를 실행해, 두 항목이 목록에 **나오지 않는지** 확인합니다.
