"""환경 변수와 공통 설정."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# 색인과 검색이 함께 쓰는 값. 바꾸면 색인을 다시 만들어야 한다.
EMBEDDING_MODEL = "furiosa-ai/Qwen3-Embedding-8B"
CHROMA_DIR = PROJECT_ROOT / "chroma_db"
COLLECTION_NAME = "jeonse_docs"
DISTANCE_METRIC = "cosine"
# 답변의 기준이 되는 법령. 색인할 때 붙인 이름으로 검색에서 따로 고른다.
LAW_TITLE = "주택임대차보호법"

# 요청별 측정 기록. Git에 올리지 않는다.
REQUEST_LOG = PROJECT_ROOT / "results" / "requests.jsonl"

REQUIRED_VARIABLES = ("RNGD_BASE_URL", "RNGD_API_KEY", "RNGD_MODEL")


class ConfigError(Exception):
    """필수 환경 변수가 빠졌을 때 발생한다."""


@dataclass(frozen=True)
class Settings:
    base_url: str
    api_key: str = field(repr=False)
    model: str


def load_settings(env_file: Path = PROJECT_ROOT / ".env") -> Settings:
    """`.env`와 환경 변수를 읽는다. 오류에는 변수 이름만 담는다."""
    load_dotenv(env_file)
    values = {name: os.getenv(name, "").strip() for name in REQUIRED_VARIABLES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        raise ConfigError(f".env에 다음 값이 없습니다: {', '.join(missing)}")
    return Settings(
        base_url=values["RNGD_BASE_URL"],
        api_key=values["RNGD_API_KEY"],
        model=values["RNGD_MODEL"],
    )
