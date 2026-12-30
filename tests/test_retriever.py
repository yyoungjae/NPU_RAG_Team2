import threading
import time
from concurrent.futures import ThreadPoolExecutor

import chromadb
import pytest
from langchain_core.embeddings import Embeddings

from app import config
from app.rag.retriever import (
    REFERENCE_GROUP,
    SOURCE_GROUPS,
    IndexNotReadyError,
    RetrievedChunk,
    rank_chunks,
    search,
    tokenize,
)

LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조"}
OTHER_LAW = {"type": "law", "title": "주민등록법", "article": "제16조"}
GUIDE = {"type": "guide", "title": "안내서", "printed_page": 22}
CASE = {"type": "case", "title": "판례"}
EASYLAW = {"type": "easylaw", "title": "생활법령", "printed_page": 26}


class FakeEmbeddings(Embeddings):
    def embed_documents(self, texts):
        raise AssertionError("검색은 질문만 임베딩해야 한다")

    def embed_query(self, text):
        return [1.0, 0.0]


@pytest.fixture
def add_chunks(tmp_path, monkeypatch):
    """(ID, 메타데이터, 본문, 질문과의 거리 정도)를 임시 색인에 넣는다."""
    monkeypatch.setattr(config, "CHROMA_DIR", tmp_path / "chroma_db")

    def add(rows):
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
        collection = client.create_collection(
            config.COLLECTION_NAME,
            configuration={"hnsw": {"space": config.DISTANCE_METRIC}},
            embedding_function=None,
        )
        ids, metadatas, documents, offsets = zip(*rows)
        collection.add(
            ids=list(ids),
            metadatas=list(metadatas),
            documents=list(documents),
            embeddings=[[1.0, offset] for offset in offsets],
        )

    return add


def test_search_returns_text_metadata_and_distance(add_chunks):
    add_chunks([("law-제3조-0", LAW, "대항력 본문", 0.0)])
    [chunk] = search("대항력", FakeEmbeddings())
    assert (chunk.id, chunk.text, chunk.metadata) == ("law-제3조-0", "대항력 본문", LAW)
    assert chunk.distance == pytest.approx(0, abs=1e-6)


def test_closer_extra_sources_do_not_push_out_law_and_guide(add_chunks):
    rows = [(f"easylaw-{n}", EASYLAW, "대항력", 0.01 * n) for n in range(30)]
    rows += [(f"other-{n}", OTHER_LAW, "대항력", 0.01 * n) for n in range(30)]
    rows += [("case", CASE, "대항력", 0.5)]
    rows += [("law", LAW, "대항력", 2.0), ("guide", GUIDE, "대항력", 2.0)]
    add_chunks(rows)
    ids = [chunk.id for chunk in search("대항력", FakeEmbeddings())]
    assert ids[:2] == ["law", "guide"]
    assert len(ids) == 2 + SOURCE_GROUPS[2][1] + REFERENCE_GROUP[1]
    assert len(ids) == len(set(ids))


def test_search_works_without_extra_sources(add_chunks):
    add_chunks([("law", LAW, "본문", 0.1), ("guide", GUIDE, "본문", 0.2)])
    ids = [chunk.id for chunk in search("대항력", FakeEmbeddings())]
    assert ids == ["law", "guide"]


def make_chunk(chunk_id, text, distance):
    return RetrievedChunk(chunk_id, text, LAW, distance)


def test_keyword_match_raises_rank():
    chunks = [
        make_chunk("a", "보증금 반환", 0.1),
        make_chunk("b", "계약 갱신", 0.2),
        make_chunk("c", "확정일자(確定日字)를 갖춘 임차인", 0.3),
    ]
    ranked = rank_chunks("확정일자의 효력은?", chunks)
    assert [chunk.id for chunk in ranked] == ["c", "a", "b"]


def test_reference_words_find_differently_worded_evidence(add_chunks):
    rows = [(f"guide-{n}", GUIDE, "계약서 작성", 0.1 + 0.01 * n) for n in range(10)]
    rows += [("target", GUIDE, "우선변제권을 갖춘다", 0.5)]
    add_chunks(rows)
    assert "target" not in [c.id for c in search("확정일자", FakeEmbeddings())]

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    client.get_collection(config.COLLECTION_NAME, embedding_function=None).add(
        ids=["easylaw"],
        metadatas=[EASYLAW],
        documents=["확정일자를 받으면 우선변제권이 생긴다"],
        embeddings=[[1.0, 0.0]],
    )
    ids = [chunk.id for chunk in search("확정일자", FakeEmbeddings())]
    assert "target" in ids
    assert ids[-1] == "easylaw"


def test_vector_order_is_kept_without_keyword_match():
    chunks = [make_chunk("far", "가나", 0.9), make_chunk("near", "다라", 0.1)]
    ranked = rank_chunks("신탁등기", chunks)
    assert [chunk.id for chunk in ranked] == ["near", "far"]
    assert rank_chunks("신탁등기", []) == []


def test_tokenize_drops_hanja_and_overlaps():
    assert tokenize("대항력(對抗力)이 HUG") == ["대항", "항력", "력이", "hu", "ug"]


class UnusedEmbeddings(FakeEmbeddings):
    def embed_query(self, text):
        raise AssertionError("색인이 없으면 임베딩을 호출하지 않아야 한다")


def test_missing_or_empty_index_raises(tmp_path, monkeypatch):
    path = tmp_path / "chroma_db"
    monkeypatch.setattr(config, "CHROMA_DIR", path)

    # 폴더 없음, 빈 폴더
    with pytest.raises(IndexNotReadyError):
        search("대항력", UnusedEmbeddings())
    assert not path.exists()
    path.mkdir()
    with pytest.raises(IndexNotReadyError):
        search("대항력", UnusedEmbeddings())

    # DB는 있지만 컬렉션 없음, 컬렉션은 있지만 청크 없음
    client = chromadb.PersistentClient(path=str(path))
    with pytest.raises(IndexNotReadyError):
        search("대항력", UnusedEmbeddings())
    client.create_collection(config.COLLECTION_NAME, embedding_function=None)
    with pytest.raises(IndexNotReadyError):
        search("대항력", UnusedEmbeddings())


def test_chroma_is_opened_one_at_a_time(add_chunks, monkeypatch):
    add_chunks([("law", LAW, "대항력", 0.1)])
    opening = threading.Semaphore(1)
    overlaps = []
    original = chromadb.PersistentClient

    def open_slowly(*args, **kwargs):
        if not opening.acquire(blocking=False):
            overlaps.append(True)
            return original(*args, **kwargs)
        try:
            time.sleep(0.05)
            return original(*args, **kwargs)
        finally:
            opening.release()

    monkeypatch.setattr(chromadb, "PersistentClient", open_slowly)
    with ThreadPoolExecutor(4) as pool:
        found = list(pool.map(lambda _: search("대항력", FakeEmbeddings()), range(4)))
    assert [len(chunks) for chunks in found] == [1] * 4
    assert overlaps == []


def test_fraud_types_are_found_in_page_order():
    from app.rag.retriever import RetrievedChunk, asks_fraud_types, find_fraud_types

    def chunk(name, text, page):
        return RetrievedChunk(name, text, {"type": "guide", "printed_page": page}, 0.1)

    chunks = [
        chunk("c", "앞 내용\n2-6 신탁사기\n본문", 91),
        chunk("a", "2-1 임대인 관련 사기\n본문", 82),
        chunk("b", "이어지는 본문", 83),
        chunk("d", "2-1 전세계약의 성립\n본문", 49),
    ]
    assert [item.id for item in find_fraud_types(chunks)] == ["a", "c"]
    for question in ("전세사기 종류", "전세사기 유형에는 어떤 것이 있나요?", "전세 사기 수법 알려줘"):
        assert asks_fraud_types(question)
    for question in ("전세사기 예방 방법", "전세사기 피해 지원 종류", "전세사기 확인 방법", "주택의 종류", "전세사기를 당했어요"):
        assert not asks_fraud_types(question)
