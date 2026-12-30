"""질문마다 처리 시간과 결과를 results/requests.jsonl에 한 줄씩 남긴다."""

import json
import logging
import threading
from datetime import datetime

from app import config

logger = logging.getLogger(__name__)
# 여러 요청의 기록이 한 줄에 섞이지 않게 한다.
WRITE_LOCK = threading.Lock()


def record_request(
    *,
    question_id: str | None,
    model: str | None,
    retrieval_ms: int | None,
    generation_ms: int | None,
    total_ms: int,
    success: bool,
    error_code: str | None = None,
    grounded: bool | None = None,
    sources: list[dict] | None = None,
) -> None:
    """질문 원문은 개인정보가 들어 있을 수 있어 받지도 남기지도 않는다."""
    record = {
        "asked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "question_id": question_id,
        "model": model,
        "retrieval_ms": retrieval_ms,
        "generation_ms": generation_ms,
        "total_ms": total_ms,
        "success": success,
        "error_code": error_code,
        "grounded": grounded,
        "sources": sources or [],
    }
    try:
        with WRITE_LOCK:
            config.REQUEST_LOG.parent.mkdir(parents=True, exist_ok=True)
            with config.REQUEST_LOG.open("a", encoding="utf-8") as file:
                file.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as error:
        # 기록을 못 남겨도 사용자의 답변은 막지 않는다.
        logger.warning("측정 기록을 저장하지 못했습니다: %s", type(error).__name__)
