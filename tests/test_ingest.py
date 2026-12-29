import chromadb
import pytest
from pypdf import PdfWriter

from app import config
from scripts.ingest import (
    CHECKLIST_TITLE,
    CHUNK_SIZE,
    GUIDE_PDF,
    GUIDE_TITLE,
    LAW_PDF,
    Chunk,
    extract_pages,
    find_empty_pages,
    find_printed_page,
    make_ids,
    save_chunks,
    split_articles,
    split_guide,
    split_law,
)


@pytest.fixture(scope="module")
def guide_pages():
    """실제 안내서. 추출이 느려 한 번만 읽는다."""
    if not GUIDE_PDF.is_file():
        pytest.skip("안내서 원문이 없음")
    return extract_pages(GUIDE_PDF)


def test_extract_keeps_blank_pages(tmp_path):
    path = tmp_path / "blank.pdf"
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=100, height=100)
    writer.write(path)
    assert extract_pages(path) == ["", "", ""]


def test_empty_pages_use_one_based_pdf_order():
    assert find_empty_pages(["본문", "", "본문", " \n "]) == [2, 4]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Ⅱ. 전세계약 제대로 알고 하기 _ 21\n2 전세계약 체결 시", 21),
        ("22 _  전세사기피해 예방을 위한 전세계약 제대로 알고 하기\n본문", 22),
        ("2. 전세계약 체결 시\n본문 _ 21", None),
        ("", None),
    ],
)
def test_find_printed_page(text, expected):
    assert find_printed_page(text) == expected


def test_printed_pages_in_real_guide(guide_pages):
    assert find_printed_page(guide_pages[23 - 1]) == 21
    assert find_printed_page(guide_pages[24 - 1]) == 22


def test_split_guide_metadata_and_page_boundaries():
    # 쪽마다 다른 글자를 써서 청크에 두 쪽이 섞이면 드러나게 한다.
    pages = [
        "가" * 900,
        "나" * 900,
        "",
        "2 _  안내서\n" + "다" * 900,
        "Ⅰ. 전세의 이해 _ 3\n" + "라" * 900,
        "4 _  머리글만 있는 쪽",
        "번호 없는 간지",
    ]
    chunks = split_guide(pages)

    assert {c.metadata["pdf_page"] for c in chunks} == {1, 2, 4, 5}
    for chunk in chunks:
        page = chunk.metadata["pdf_page"]
        assert set(chunk.text) == {{1: "가", 2: "나", 4: "다", 5: "라"}[page]}
        assert len(chunk.text) <= CHUNK_SIZE
        assert chunk.metadata["type"] == "guide"
        if page in (1, 2):
            assert chunk.metadata["title"] == CHECKLIST_TITLE
            assert "printed_page" not in chunk.metadata
        else:
            assert chunk.metadata["title"] == GUIDE_TITLE
            assert chunk.metadata["printed_page"] == page - 2


def test_split_real_guide(guide_pages):
    chunks = split_guide(guide_pages)
    for chunk in chunks:
        assert chunk.text in guide_pages[chunk.metadata["pdf_page"] - 1]
        if chunk.metadata["pdf_page"] > 2:
            assert chunk.metadata["printed_page"] == chunk.metadata["pdf_page"] - 2
    page_22 = "".join(c.text for c in chunks if c.metadata.get("printed_page") == 22)
    assert "대항력" in page_22 and "우선변제권" in page_22


LAW_HEADER = "법제처      {}      국가법령정보센터\n주택임대차보호법\n"
LAW_PAGES = [
    LAW_HEADER.format(1) + """주택임대차보호법 ( 약칭: 주택임대차법 )
[시행 2026. 1. 2.] [법률 제21065호, 2025. 10. 1., 타법개정]
제3조(대항력 등) ① 다음 날부터 효력이 생긴다. 이 경우
제3조의2제2항에 따른 권리와
제4조에 따른 기간을 본다.""",
    LAW_HEADER.format(2) + """② 다음 쪽에서 이어지는 항
제3조의2(보증금의 회수) ① 첫째 항
② 우선하여 변제받을 권리가 있다.
제5조 삭제 <1989. 12. 30.>
제6조(계약의 갱신) 본문
부칙 <제21065호,2025. 10. 1.>
제1조(시행일) 부칙 본문""",
]


def test_split_articles():
    articles = dict(split_articles(LAW_PAGES))
    assert list(articles) == ["제3조", "제3조의2", "제6조"]
    # 다른 조문을 언급한 줄과 쪽 경계에서 잘리지 않는다.
    assert "제4조에 따른 기간을 본다.\n② 다음 쪽에서" in articles["제3조"]
    assert "우선하여 변제" not in articles["제3조"]
    assert "우선하여 변제" in articles["제3조의2"]
    assert "삭제" not in articles["제3조의2"]
    assert articles["제6조"] == "제6조(계약의 갱신) 본문"


def test_split_law_metadata():
    chunks = split_law(LAW_PAGES)
    assert chunks[0].metadata == {
        "type": "law",
        "title": "주택임대차보호법",
        "article": "제3조",
        "effective_date": "2026-01-02",
    }


@pytest.mark.skipif(not LAW_PDF.is_file(), reason="법령 원문이 없음")
def test_split_real_law():
    chunks = split_law(extract_pages(LAW_PDF))
    # 제1조~제31조에서 삭제된 제5조를 빼고 "제N조의M" 11개를 더한 수
    assert len({c.metadata["article"] for c in chunks}) == 41
    for chunk in chunks:
        assert chunk.text.startswith(chunk.metadata["article"] + "(")
        assert len(chunk.text) <= CHUNK_SIZE
        assert "국가법령정보센터" not in chunk.text
    priority = [c for c in chunks if "후순위권리" in c.text and "확정일자" in c.text]
    assert {c.metadata["article"] for c in priority} == {"제3조의2"}


class FakeEmbeddings:
    def embed_documents(self, texts):
        return [[float(len(text)), 1.0] for text in texts]


class FailingEmbeddings:
    def embed_documents(self, texts):
        raise RuntimeError


def guide_chunk(page, text="본문"):
    return Chunk(text, {"type": "guide", "title": GUIDE_TITLE, "pdf_page": page})


def law_chunk(article):
    return Chunk("조문", {"type": "law", "title": "주택임대차보호법", "article": article})


def test_make_ids():
    chunks = [guide_chunk(23), guide_chunk(23), law_chunk("제3조"), law_chunk("제3조의2")]
    assert make_ids(chunks) == [
        "guide-023-0",
        "guide-023-1",
        "law-제3조-0",
        "law-제3조의2-0",
    ]


def test_save_chunks_is_repeatable_and_removes_stale(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "CHROMA_DIR", tmp_path / "chroma_db")
    first = [guide_chunk(4), guide_chunk(5), law_chunk("제3조")]
    assert save_chunks(first, FakeEmbeddings()) == (3, 0)
    assert save_chunks(first, FakeEmbeddings()) == (3, 0)

    # 임베딩이 실패하면 기존 색인을 건드리지 않는다.
    with pytest.raises(RuntimeError):
        save_chunks([guide_chunk(9)], FailingEmbeddings())

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    collection = client.get_collection(config.COLLECTION_NAME, embedding_function=None)
    assert collection.count() == 3
    assert collection.configuration["hnsw"]["space"] == "cosine"

    # 5쪽이 사라지고 4쪽 내용이 바뀐 경우
    changed = [guide_chunk(4, "바뀐 본문"), law_chunk("제3조")]
    assert save_chunks(changed, FakeEmbeddings()) == (2, 1)
    stored = collection.get()
    assert set(stored["ids"]) == {"guide-004-0", "law-제3조-0"}
    assert "바뀐 본문" in stored["documents"]
