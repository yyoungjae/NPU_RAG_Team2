import pytest

from scripts import ingest
from scripts.ingest import (
    CHUNK_SIZE,
    EASYLAW_SOURCE,
    EXTRA_DIR,
    detect_source,
    drop_pending_articles,
    extract_pages,
    load_extra,
    make_ids,
    read_laws,
    split_articles,
    split_case,
    split_easylaw,
    split_law,
)


def header(number, title):
    return f"법제처      {number}      국가법령정보센\n터\n{title}\n"


LAW = [
    header(1, "주민등록법")
    + """주민등록법
 ( 약칭: 주민법 )
[시행 2025. 7. 22.] [법률 제20677호, 2025. 1. 21., 타법개정]
행정안전부 (주민과) 044-205-3143
       제1장 총칙
제1조(목적) 현행 본문
제1조(목적) 개정 본문
[시행일: 2027. 1. 1.] 제1조
제1조의2
[제9조로 이동 <2013. 12. 30.>]
       제2장의2 신고 <신설 2020. 8. 18.>""",
    header(2, "주민등록법")
    + """제2조(전입신고) ① 첫째 항
[시행일: 2023. 10. 19.] 제2조제1항
제3조(신설) 새 조문
[시행일: 2027. 6. 17.] 제3조""",
]

BOOK = [
    "주택임대차보호법\n법제처 국가법령정보센터",
    header(1, "목       차") + "1. 주택임대차보호법",
    header(2, "「주택임대차보호법」")
    + "제1조(목적) 앞부분\n주택임대차보호법\n[시행 2026. 1. 2.] [법률]\n법무부 02-2110-3164",
    header(3, "「주택임대차보호법」") + "뒷부분\n부칙 <제1호>\n제1조(시행일) 부칙",
    header(2, "「주택임대차보호법...」")
    + "제1조(목적) 시행령 본문\n주택임대차보호법 시행령\n[시행 2026. 7. 1.] [대통령령]",
    "주택임대차보호법\n제작일자 : 2026. 7. 1",
]

CASE = [
    header(1, '"건물명도" (판례, 99다9981)')
    + """건물명도
[대법원 1999. 5. 25. 99다9981]
【판시사항】
쟁점
【판결요지】
익일 오전 영시부터 대항력이 생긴다.
【참조조문】
주택임대차보호법 제3조
【전문】
【원고, 상고인】 원고""",
    header(2, '"건물명도" (판례, 99다9981)')
    + "【이 유】 상고이유를 본다.\n</u>\n주문과 같이 판결한다.\n대법관 갑(재판장) 을(주심)",
]


def easy(number, body):
    return f"{body}\n찾기 쉬운 생활법령\n{number} / 5"


DOTS = " . . . . . . . . "
EASYLAW = [
    "주택임대차",
    easy(2, "이 정보는 2026년 11월 30일 기준으로 작성된 것입니다.\n안내문\n[ 주택임대차 ]\n소개"),
    easy(3, f"1. 계약{DOTS}4\n1.1.1. 대항력{DOTS}4\n1.1.2. 우선변제권{DOTS}5"),
    easy(4, "1. 계약\n1.1.1. 대항력\n대항력 본문\n1. 목록 항목"),
    easy(5, "이어지는 대항력\n1.1.2. 우선변제권\n우선변제권 본문"),
]


def test_detect_source():
    kinds = [detect_source(pages) for pages in (LAW, BOOK, CASE, EASYLAW)]
    assert kinds == ["law", "law", "case", "easylaw"]
    assert detect_source(["아무 문서"]) is None
    assert detect_source([]) is None


def test_standalone_law_keeps_only_current_articles():
    [(title, pages)] = read_laws(LAW)
    assert title == "주민등록법"
    kept, dropped = drop_pending_articles(split_articles(pages, title), "2025-07-22")
    assert kept[0] == ("제1조", "제1조(목적) 현행 본문")
    assert [article for article, _ in kept] == ["제1조", "제2조"]
    assert dropped == ["제1조", "제3조"]

    chunks = split_law(pages, title)
    assert chunks[0].text == "주민등록법 제1조(목적)\n현행 본문"
    assert chunks[0].metadata["effective_date"] == "2025-07-22"


def test_unexplained_duplicate_article_fails():
    with pytest.raises(ValueError):
        drop_pending_articles([("제1조", "가"), ("제1조", "나")], "2025-01-01")


def test_law_book_is_split_per_law():
    laws = dict(read_laws(BOOK))
    assert list(laws) == ["주택임대차보호법", "주택임대차보호법 시행령"]
    chunks = [c for title, pages in laws.items() for c in split_law(pages, title)]
    assert chunks[0].text == "제1조(목적)\n앞부분\n뒷부분"
    assert chunks[1].metadata["effective_date"] == "2026-07-01"
    # 기존 법령 ID는 그대로 두고, 다른 법령의 같은 조문과 겹치지 않는다.
    assert make_ids(chunks) == ["law-제1조-0", "law-주택임대차보호법 시행령-제1조-0"]


def test_split_case():
    chunks = split_case(CASE)
    assert chunks[0].metadata == {
        "type": "case",
        "title": "대법원 1999. 5. 25. 99다9981 (건물명도)",
        "case_number": "99다9981",
        "decision_date": "1999-05-25",
        "section": "판결요지",
    }
    assert "참조조문: 주택임대차보호법 제3조" in chunks[0].text
    assert chunks[1].text.endswith("주문과 같이 판결한다.")
    text = "".join(c.text for c in chunks)
    assert "원고" not in text and "</u>" not in text
    assert make_ids(chunks) == ["case-99다9981-판결요지-0", "case-99다9981-이유-0"]


def test_split_easylaw():
    chunks = split_easylaw(EASYLAW)
    assert [c.text for c in chunks] == [
        "1.1.1. 대항력\n대항력 본문\n1. 목록 항목",
        "1.1.1. 대항력\n이어지는 대항력",
        "1.1.2. 우선변제권\n우선변제권 본문",
    ]
    assert chunks[0].metadata == {
        "type": "easylaw",
        "title": f"{EASYLAW_SOURCE} - 주택임대차",
        "section": "1.1.1. 대항력",
        "pdf_page": 4,
        "printed_page": 4,
        "as_of_date": "2026-11-30",
    }
    assert make_ids(chunks)[1:] == ["easylaw-주택임대차-005-0", "easylaw-주택임대차-005-1"]


@pytest.fixture
def fake_data(tmp_path, monkeypatch):
    """파일 이름에 따라 준비한 텍스트를 돌려주는 가짜 data 폴더."""
    extra = tmp_path / "extra"
    extra.mkdir()
    files = {"guide.pdf": ["안내서"]}
    (tmp_path / "guide.pdf").touch()
    monkeypatch.setattr(ingest, "GUIDE_PDF", tmp_path / "guide.pdf")
    monkeypatch.setattr(ingest, "LAW_PDF", tmp_path / "law.pdf")
    monkeypatch.setattr(ingest, "EXTRA_DIR", extra)
    monkeypatch.setattr(ingest, "extract_pages", lambda path: files[path.name])

    def add(name, pages):
        files[name] = pages
        (extra / name).touch()

    return add


def test_duplicates_are_skipped(fake_data):
    fake_data("a.pdf", BOOK)
    fake_data("b.pdf", CASE)
    fake_data("c.pdf", CASE)
    chunks = load_extra({"주택임대차보호법"})
    assert {c.metadata["title"] for c in chunks} == {
        "주택임대차보호법 시행령",
        "대법원 1999. 5. 25. 99다9981 (건물명도)",
    }
    assert len(chunks) == 3


def test_main_dry_run_with_law_from_extra(fake_data, capsys):
    assert ingest.main(["--dry-run"]) == 1
    fake_data("case.pdf", CASE)
    assert ingest.main(["--dry-run"]) == 1  # 주택임대차보호법이 없다
    fake_data("book.pdf", BOOK)
    assert ingest.main(["--dry-run"]) == 0
    assert "전체 청크: 5개" in capsys.readouterr().out


def test_main_stops_on_unknown_file(fake_data, capsys):
    fake_data("book.pdf", BOOK)
    fake_data("unknown.pdf", ["아무 문서"])
    assert ingest.main(["--dry-run"]) == 1
    assert "unknown.pdf" in capsys.readouterr().out


def real_file(pattern):
    found = sorted(EXTRA_DIR.glob(pattern))
    if not found:
        pytest.skip("추가 자료 원문이 없음")
    return extract_pages(found[0])


def test_real_law_book():
    laws = dict(read_laws(real_file("*주택임대차보호법_법령집*.pdf")))
    assert "주택임대차보호법 시행령" in laws
    chunks = split_law(laws["주택임대차보호법"])
    assert len({c.metadata["article"] for c in chunks}) == 41
    priority = [c for c in chunks if "후순위권리" in c.text and "확정일자" in c.text]
    assert {c.metadata["article"] for c in priority} == {"제3조의2"}
    for title, pages in laws.items():
        for chunk in split_law(pages, title):
            assert len(chunk.text) <= CHUNK_SIZE
            assert "국가법령정보센터" not in chunk.text and "[시행 " not in chunk.text


def test_real_case():
    chunks = split_case(real_file("*99다9981*.pdf"))
    assert chunks[0].metadata["case_number"] == "99다9981"
    assert "오전 영시" in chunks[0].text
