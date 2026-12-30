import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.rag import articles
from app.rag.articles import ArticleNotFoundError, WordList, get_article, join_lines, merge_parts
from app.rag.retriever import IndexNotReadyError

HEAD = "제3조(「민법」에 따른 등기(登記) 효력)"
LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조", "effective_date": "2026-01-02"}


class FakeCollection:
    # 조각이 순서 없이 나오고, 다른 법에도 같은 조문 번호가 있다.
    chunks = [
        ("law-제3조-10", f"{HEAD}\n③ 셋째 항이다.", LAW),
        ("law-제3조-2", f"{HEAD}\n② 둘째 항이다.\n③ 셋째 항이다.", LAW),
        ("law-제3조-0", f"{HEAD}\n① 첫째 항이다.\n② 둘째 항이다.", LAW),
        ("law-주민등록법-제3조-0", "주민등록법 제3조(감독)\n다른 법이다.", LAW | {"title": "주민등록법"}),
    ]

    def get(self, where, include):
        assert where == {"type": "law"}
        ids, documents, metadatas = zip(*self.chunks)
        return {"ids": ids, "documents": documents, "metadatas": metadatas}


@pytest.fixture
def index(monkeypatch):
    monkeypatch.setattr(articles, "open_collection", FakeCollection)


def test_article_joins_parts_in_order_without_repeats(index):
    article = get_article(config.LAW_TITLE, "제3조")
    assert article.text == f"{HEAD}\n① 첫째 항이다.\n② 둘째 항이다.\n③ 셋째 항이다."
    assert article.effective_date == "2026-01-02"
    assert get_article("주민등록법", "제3조").text == "제3조(감독)\n다른 법이다."


def test_unknown_article(index):
    with pytest.raises(ArticleNotFoundError):
        get_article(config.LAW_TITLE, "제99조")


def test_parts_without_overlap_start_on_new_line():
    assert merge_parts(["① 하나", "② 둘"]) == "① 하나\n② 둘"


def test_lines_are_joined_by_word():
    words = WordList(["앞 임차주택에 대하여 이해관계인은 경매법원이 하여야 한다. 뒤"])
    text = (
        "① 임\n차주택에 대하여 이해관계인은\n경매법원이 하여야 한\n다. <개정 2008. 3. 21.,\n"
        "2013. 8. 13.>\n1. 첫째\n가. 하나\n나. 둘\n2. 둘째"
    )
    assert join_lines(text, words) == (
        "① 임차주택에 대하여 이해관계인은 경매법원이 하여야 한다. "
        "<개정 2008. 3. 21., 2013. 8. 13.>\n1. 첫째\n가. 하나\n나. 둘\n2. 둘째"
    )


def test_article_api(index):
    client = TestClient(app)
    params = {"title": config.LAW_TITLE, "article": "제3조"}
    response = client.get("/api/articles", params=params)
    assert response.status_code == 200
    assert response.json()["text"].startswith(HEAD)
    missing = client.get("/api/articles", params=params | {"article": "제99조"})
    assert (missing.status_code, missing.json()["error"]["code"]) == (404, "ARTICLE_NOT_FOUND")


def test_article_api_without_index(monkeypatch):
    def fail():
        raise IndexNotReadyError("색인 폴더가 없습니다.")

    monkeypatch.setattr(articles, "open_collection", fail)
    response = TestClient(app).get("/api/articles", params={"title": "법", "article": "제1조"})
    assert (response.status_code, response.json()["error"]["code"]) == (503, "INDEX_NOT_READY")


LONG = "② 둘째 항은 확정일자를 갖춘 임차인이 " + "보증금을 우선하여 " * 40 + "받는다."
ARTICLE = articles.Article(
    config.LAW_TITLE, "제3조", "2026-01-02", f"{HEAD}\n① 첫째 항은 인도와 주민등록이다.\n{LONG}\n[전문개정 2008. 3. 21.]"
)


def test_paragraph_is_complete_even_when_chunk_is_cut():
    chunk = f"{HEAD}\n① 첫째 항은 인도와 주민등록이다.\n{LONG[:150]}"
    assert articles.find_paragraph(ARTICLE, chunk, "확정일자를 갖추면 보증금을 받습니다.") == LONG
    first = articles.find_paragraph(ARTICLE, chunk, "인도와 주민등록을 마치면 됩니다.")
    assert first == "① 첫째 항은 인도와 주민등록이다."


def test_paragraph_must_be_in_cited_chunk():
    chunk = f"{HEAD}\n① 첫째 항은 인도와 주민등록이다."
    assert articles.find_paragraph(ARTICLE, chunk, "확정일자를 갖춘 보증금 항").startswith("①")
    assert articles.find_paragraph(ARTICLE, "관계없는 본문", "확정일자") is None
