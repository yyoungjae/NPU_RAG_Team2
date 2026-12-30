import json

import pytest
from langchain_core.language_models import FakeListChatModel

from app import config
from app.rag import pipeline
from app.rag.clients import NpuTimeoutError
from app.rag.retriever import IndexNotReadyError, RetrievedChunk
from scripts import evaluate

LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조"}
GUIDE = {"type": "guide", "title": "안내서", "printed_page": 22}
CHUNKS = [
    RetrievedChunk("1", "비밀 본문", LAW, 0.1),
    RetrievedChunk("2", "비밀 본문", GUIDE, 0.2),
]


@pytest.fixture(autouse=True)
def fake_npu(monkeypatch):
    llm = FakeListChatModel(responses=["다음 날부터 생깁니다. [2][1]"])
    steps_llm = FakeListChatModel(responses=["1. 비밀 본문을 보세요. [1]"])
    monkeypatch.setattr(pipeline, "get_clients", lambda: ("test-model", None, llm, steps_llm))
    monkeypatch.setattr(pipeline, "search", lambda question, embeddings: CHUNKS)


def run(tmp_path, *argv):
    assert evaluate.main(list(argv), tmp_path) == 0
    (path,) = tmp_path.glob("evaluation-*.json")
    return json.loads(path.read_text(encoding="utf-8")), path


def test_saves_every_run(tmp_path, request_log):
    report, path = run(tmp_path, "--repeat", "2")
    assert (report["repeat"], report["model"], len(report["runs"])) == (2, "test-model", 10)
    pairs = {(r["question_id"], r["attempt"]) for r in report["runs"]}
    assert pairs == {(f"Q{n}", attempt) for n in range(1, 6) for attempt in (1, 2)}
    first = report["runs"][0]
    assert first["success"] and first["grounded"]
    assert first["answer"] == "다음 날부터 생깁니다. [1][2]"
    assert [(s["page"], s["article"]) for s in first["sources"]] == [(22, None), (None, "제3조")]
    assert all(s["in_search_results"] for s in first["sources"])
    assert first["next_steps"] == ["비밀 본문을 보세요. [2]"]
    assert all(first[name] >= 0 for name in ("retrieval_ms", "generation_ms", "total_ms"))
    assert report["summary"]["sources_in_search_results"] == 20

    sheet = path.with_suffix(".md").read_text(encoding="utf-8")
    assert "| Q3 | | | |" in sheet and "[1] 안내서 22쪽" in sheet
    assert "1. 비밀 본문을 보세요. [2]" in sheet
    # 모델이 쓴 할 일 말고 자료의 본문은 저장하지 않는다.
    assert "excerpt" not in sheet + path.read_text(encoding="utf-8")
    # 측정 기록에도 질문 번호가 남는다.
    assert '"question_id": "Q1"' in request_log.read_text(encoding="utf-8")


def test_saves_failures_and_continues(tmp_path, monkeypatch):
    real_ask = pipeline.ask

    def ask(question, question_id):
        if question_id == "Q2":
            raise NpuTimeoutError("비밀 오류")
        return real_ask(question, question_id)

    monkeypatch.setattr(pipeline, "ask", ask)
    report, path = run(tmp_path)
    assert (report["summary"]["total"], report["summary"]["failed"]) == (5, 1)
    failed = report["runs"][1]
    assert (failed["success"], failed["error_code"]) == (False, "NPU_TIMEOUT")
    assert "비밀 오류" not in path.read_text(encoding="utf-8")
    assert "호출 실패: NPU_TIMEOUT" in path.with_suffix(".md").read_text(encoding="utf-8")


def test_all_failed_has_no_times(tmp_path, monkeypatch):
    def fail(*args, **kwargs):
        raise NpuTimeoutError

    monkeypatch.setattr(pipeline, "search", fail)
    report, _ = run(tmp_path)
    assert report["summary"]["failed"] == 5
    assert report["summary"]["total_ms"] is None


def test_flags_source_outside_search_results(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluate, "search_again", lambda question: CHUNKS[:1])
    report, _ = run(tmp_path)
    assert [s["in_search_results"] for s in report["runs"][0]["sources"]] == [False, True]


def test_stops_without_index(tmp_path, monkeypatch, capsys):
    def fail(*args):
        raise IndexNotReadyError("색인 폴더가 없습니다.")

    monkeypatch.setattr(pipeline, "search", fail)
    assert evaluate.main([], tmp_path) == 1
    assert "색인 폴더가 없습니다." in capsys.readouterr().out
    assert not list(tmp_path.glob("evaluation-*"))


def test_rejects_zero_repeat(tmp_path):
    with pytest.raises(SystemExit):
        evaluate.main(["--repeat", "0"], tmp_path)
