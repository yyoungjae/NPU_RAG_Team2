"""테스트 질문의 검색 결과와 기대 근거 포함 여부를 확인한다. 답변은 생성하지 않는다.

실행: uv run python -m scripts.check_retrieval
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

from langchain_core.embeddings import Embeddings
from openai import APIStatusError, OpenAIError

from app import config
from app.rag.clients import create_embeddings
from app.rag.retriever import IndexNotReadyError, RetrievedChunk, search

QUESTIONS_FILE = config.PROJECT_ROOT / "tests" / "questions.json"
RESULT_FILE = config.PROJECT_ROOT / "results" / "retrieval.json"


def find_rank(expected: dict, chunks: list[RetrievedChunk]) -> int | None:
    """기대 근거의 항목(종류, 쪽, 조문 등)이 모두 맞는 첫 청크의 순위. 없으면 None."""
    for rank, chunk in enumerate(chunks, start=1):
        if expected.items() <= chunk.metadata.items():
            return rank
    return None


def format_location(metadata: dict) -> str:
    """"제3조"나 "22쪽"처럼 문서 안의 위치. 둘 다 없으면 빈 문자열."""
    if "article" in metadata:
        return metadata["article"]
    if "printed_page" in metadata:
        return f"{metadata['printed_page']}쪽"
    return ""


def check_question(item: dict, embeddings: Embeddings) -> dict:
    started = time.perf_counter()
    chunks = search(item["question"], embeddings)
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    return {
        "id": item["id"],
        "question": item["question"],
        "retrieval_ms": elapsed_ms,
        "expected": [
            {**expected, "rank": find_rank(expected, chunks)}
            for expected in item["expected_sources"]
        ],
        # 안내서 원문을 재배포하지 않도록 본문은 저장하지 않는다.
        "results": [
            {
                "rank": rank,
                "id": chunk.id,
                "type": chunk.metadata["type"],
                "title": chunk.metadata["title"],
                "location": format_location(chunk.metadata),
                "distance": round(chunk.distance, 4),
            }
            for rank, chunk in enumerate(chunks, start=1)
        ],
    }


def print_result(result: dict) -> None:
    print(f"\n[{result['id']}] {result['question']} ({result['retrieval_ms']}ms)")
    for row in result["results"]:
        source = f"{row['title']} {row['location']}".strip()
        print(f"  {row['rank']:>2}. {row['distance']:.3f}  {source}")
    if not result["expected"]:
        print("  기대 근거: 없음 (근거 없음으로 답해야 하는 질문)")
    for expected in result["expected"]:
        name = f"{expected.get('title', '안내서')} {format_location(expected)}"
        rank = expected["rank"]
        print(f"  기대 근거: {name} → {f'{rank}위' if rank else '없음'}")


def main(result_file: Path = RESULT_FILE) -> int:
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    try:
        embeddings = create_embeddings(config.load_settings())
        results = [check_question(item, embeddings) for item in questions]
    except config.ConfigError as error:
        print(error)
        return 1
    except IndexNotReadyError as error:
        print(f"{error} 색인을 먼저 준비해 주세요.")
        return 1
    except OpenAIError as error:
        # 오류 본문에 키 일부가 담길 수 있어 종류만 출력한다.
        status = f" HTTP {error.status_code}" if isinstance(error, APIStatusError) else ""
        print(f"임베딩 호출 실패: {type(error).__name__}{status}")
        return 1

    for result in results:
        print_result(result)
    ranks = [expected["rank"] for result in results for expected in result["expected"]]
    found = sum(rank is not None for rank in ranks)
    print(f"\n[요약] 기대 근거 {len(ranks)}개 중 {found}개가 검색 결과에 있음")

    report = {
        "checked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "embedding_model": config.EMBEDDING_MODEL,
        "expected_total": len(ranks),
        "expected_found": found,
        "questions": results,
    }
    result_file.parent.mkdir(exist_ok=True)
    result_file.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"[저장] {result_file}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
