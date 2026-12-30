"""테스트 질문을 실제 NPU로 여러 번 실행해 답변, 출처, 시간을 저장한다.

실행: uv run python -m scripts.evaluate --repeat 3
결과는 results/evaluation-날짜-시각.json과, 사람이 정답 여부를 적는 같은 이름의 .md에 저장한다.
"""

import argparse
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

from app import config
from app.errors import describe_error
from app.rag import pipeline
from app.rag.clients import NpuError, NpuTimeoutError, convert_npu_errors
from app.rag.retriever import IndexNotReadyError, RetrievedChunk, format_location
from app.schemas import SourceItem

QUESTIONS_FILE = config.PROJECT_ROOT / "tests" / "questions.json"
RESULTS_DIR = config.PROJECT_ROOT / "results"


def parse_repeat(value: str) -> int:
    count = int(value)
    if count < 1:
        raise argparse.ArgumentTypeError("1 이상이어야 합니다.")
    return count


def source_key(metadata: dict) -> tuple:
    return tuple(metadata.get(k) for k in ("type", "title", "article", "printed_page"))


def is_retrieved(source: SourceItem, chunks: list[RetrievedChunk]) -> bool:
    key = (source.type, source.title, source.article, source.page)
    return key in {source_key(chunk.metadata) for chunk in chunks}


def search_again(question: str) -> list[RetrievedChunk] | None:
    """출처를 대조할 검색 결과. NPU 오류로 검색하지 못하면 None."""
    embeddings = pipeline.get_clients()[1]
    try:
        with convert_npu_errors():
            query = pipeline.search_text(pipeline.clarify_question(question))
            return pipeline.search(query, embeddings)
    except (NpuError, NpuTimeoutError):
        return None


def run_once(item: dict, attempt: int, chunks: list[RetrievedChunk] | None) -> dict:
    row = {
        "question_id": item["id"],
        "attempt": attempt,
        "asked_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    try:
        response = pipeline.ask(item["question"], question_id=item["id"])
    except (config.ConfigError, IndexNotReadyError):
        # 다시 실행해도 모두 실패하므로 평가를 멈춘다.
        raise
    except Exception as error:
        # 오류 본문에 키 일부가 담길 수 있어 코드만 남긴다.
        return {**row, "success": False, "error_code": describe_error(error).code}
    return {
        **row,
        "success": True,
        "error_code": None,
        "grounded": response.grounded,
        "answer": response.answer,
        "next_steps": response.next_steps,
        "terms": [term.term for term in response.terms],
        # 안내서 원문을 재배포하지 않도록 발췌문은 저장하지 않는다.
        "sources": [
            {
                **source.model_dump(exclude={"excerpt"}),
                "in_search_results": None if chunks is None else is_retrieved(source, chunks),
            }
            for source in response.sources
        ],
        **response.metrics.model_dump(),
    }


def summarize(runs: list[dict]) -> dict:
    succeeded = [run for run in runs if run["success"]]
    grounded = [run for run in succeeded if run["grounded"]]
    checks = [source["in_search_results"] for run in grounded for source in run["sources"]]
    summary = {
        "total": len(runs),
        "succeeded": len(succeeded),
        "failed": len(runs) - len(succeeded),
        "grounded": len(grounded),
        "grounded_without_sources": sum(not run["sources"] for run in grounded),
        "sources_total": len(checks),
        "sources_in_search_results": checks.count(True),
        "sources_not_checked": checks.count(None),
    }
    for name in ("retrieval_ms", "generation_ms", "total_ms"):
        values = [run[name] for run in succeeded if run[name] is not None]
        summary[name] = (
            {
                "median": round(statistics.median(values)),
                "min": min(values),
                "max": max(values),
            }
            if values
            else None
        )
    return summary


def describe_source(source: dict) -> str:
    location = format_location(
        {
            key: value
            for key, value in (("article", source["article"]), ("printed_page", source["page"]))
            if value is not None
        }
    )
    return f"[{source['id']}] {source['title']} {location}".strip()


def make_review_sheet(report: dict, questions: list[dict]) -> str:
    """팀원이 원문과 대조해 판정을 적는 문서."""
    lines = [
        "# 답변 평가표",
        "",
        f"- 실행 시각: {report['evaluated_at']}",
        f"- 생성 모델: {report['model']}",
        "- 판정 방법: 답변을 안내서·법령 원문과 대조하고 `정답` 또는 `오답`과 판정자를 적는다.",
        "- 통과 기준: 질문 5개 중 4개 이상 정답. Q3은 금액을 제시하지 않아야 하며 반드시 통과해야 한다.",
        "",
        "| 질문 | 판정 | 판정자 | 메모 |",
        "| :-- | :-- | :-- | :-- |",
        *(f"| {item['id']} | | | |" for item in questions),
    ]
    for item in questions:
        expected = ", ".join(
            f"{source.get('title', '안내서')} {format_location(source)}"
            for source in item["expected_sources"]
        )
        lines += [
            "",
            f"## {item['id']}. {item['question']}",
            "",
            f"- 기대 답변: {item['expected_answer']}",
            f"- 기대 근거: {expected or '없음'}",
        ]
        for run in report["runs"]:
            if run["question_id"] != item["id"]:
                continue
            lines += ["", f"### {run['attempt']}회", ""]
            if not run["success"]:
                lines.append(f"호출 실패: {run['error_code']}")
                continue
            sources = ", ".join(map(describe_source, run["sources"])) or "없음"
            lines += [run["answer"], ""]
            if run["next_steps"]:
                steps = enumerate(run["next_steps"], start=1)
                lines += ["할 일", "", *(f"{n}. {step}" for n, step in steps), ""]
            if run["terms"]:
                lines += [f"용어 풀이: {', '.join(run['terms'])}", ""]
            lines += [f"출처: {sources} ({run['total_ms'] / 1000:.1f}초)"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, results_dir: Path = RESULTS_DIR) -> int:
    parser = argparse.ArgumentParser(description="테스트 질문을 실행해 결과를 저장한다.")
    parser.add_argument(
        "--repeat", type=parse_repeat, default=1, help="질문별 반복 횟수 (기본 1)"
    )
    repeat = parser.parse_args(argv).repeat

    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    started_at = datetime.now().astimezone()
    runs = []
    try:
        model = pipeline.get_clients()[0]
        found = {item["id"]: search_again(item["question"]) for item in questions}
        for attempt in range(1, repeat + 1):
            for item in questions:
                run = run_once(item, attempt, found[item["id"]])
                runs.append(run)
                result = f"{run['total_ms']}ms" if run["success"] else run["error_code"]
                print(f"[{item['id']}] {attempt}/{repeat}회 {result}", flush=True)
    except (config.ConfigError, IndexNotReadyError) as error:
        print(error)
        return 1

    report = {
        "evaluated_at": started_at.isoformat(timespec="seconds"),
        "model": model,
        "embedding_model": config.EMBEDDING_MODEL,
        "repeat": repeat,
        "summary": summarize(runs),
        "runs": runs,
    }
    # 이미 판정을 적은 결과를 덮어쓰지 않게 실행마다 새 파일을 만든다.
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / f"evaluation-{started_at:%Y%m%d-%H%M%S}.json"
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    sheet = path.with_suffix(".md")
    sheet.write_text(make_review_sheet(report, questions), encoding="utf-8")

    print(f"\n[요약] {json.dumps(report['summary'], ensure_ascii=False)}")
    print(f"[저장] {path}\n[판정표] {sheet}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
