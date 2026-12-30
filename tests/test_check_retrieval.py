import json

from app import config
from app.rag.retriever import IndexNotReadyError, RetrievedChunk
from scripts import check_retrieval
from scripts.check_retrieval import QUESTIONS_FILE, find_rank

LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조"}
OTHER_LAW = {"type": "law", "title": "주민등록법", "article": "제3조"}
GUIDE = {"type": "guide", "title": "안내서", "printed_page": 22, "pdf_page": 24}


def make_chunks(*metadatas):
    return [RetrievedChunk(str(n), "비밀 본문", m, 0.1) for n, m in enumerate(metadatas)]


def test_find_rank_checks_law_title_and_page():
    chunks = make_chunks(OTHER_LAW, LAW, GUIDE)
    assert find_rank(LAW, chunks) == 2
    assert find_rank({"type": "guide", "printed_page": 22}, chunks) == 3
    assert find_rank({"type": "guide", "printed_page": 21}, chunks) is None


def test_questions_file():
    questions = json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))
    assert [item["id"] for item in questions] == ["Q1", "Q2", "Q3", "Q4", "Q5"]
    for item in questions:
        assert item["question"] and item["expected_answer"]
        assert bool(item["expected_sources"]) == (item["id"] != "Q3")


def test_main_saves_ranks_without_text(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(config, "load_settings", lambda: None)
    monkeypatch.setattr(check_retrieval, "create_embeddings", lambda settings: None)
    monkeypatch.setattr(
        check_retrieval, "search", lambda question, embeddings: make_chunks(LAW, GUIDE)
    )
    path = tmp_path / "results" / "retrieval.json"
    assert check_retrieval.main(path) == 0
    saved = path.read_text(encoding="utf-8")
    assert "비밀 본문" not in saved
    report = json.loads(saved)
    assert [e["rank"] for e in report["questions"][0]["expected"]] == [2, 1]
    # Q1의 2개와 Q4의 안내서 22쪽
    assert (report["expected_found"], report["expected_total"]) == (3, 6)
    assert "주택임대차보호법 제3조" in capsys.readouterr().out


def test_main_reports_missing_index(tmp_path, monkeypatch, capsys):
    def fail(question, embeddings):
        raise IndexNotReadyError("색인 폴더가 없습니다.")

    monkeypatch.setattr(config, "load_settings", lambda: None)
    monkeypatch.setattr(check_retrieval, "create_embeddings", lambda settings: None)
    monkeypatch.setattr(check_retrieval, "search", fail)
    path = tmp_path / "retrieval.json"
    assert check_retrieval.main(path) == 1
    assert "색인 폴더가 없습니다." in capsys.readouterr().out
    assert not path.exists()
