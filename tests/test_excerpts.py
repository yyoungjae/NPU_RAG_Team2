"""안내서 근거가 문장 중간에서 끊기지 않는지 확인한다."""

import pytest

from app.rag import excerpts
from app.rag.excerpts import EXCERPT_LENGTH, find_sentences
from app.rag.generator import Source
from app.rag.pipeline import make_source_item


class FakeCollection:
    def __init__(self, texts):
        self.texts = texts

    def get(self, ids, include):
        found = [i for i in ids if i in self.texts]
        return {"ids": found, "documents": [self.texts[i] for i in found]}


@pytest.fixture
def index(monkeypatch):
    texts = {}
    monkeypatch.setattr(excerpts, "open_collection", lambda: FakeCollection(texts))
    return texts


def test_sentence_continues_on_next_page(index):
    index["guide-041-0"] = "• 다운계약서는 임대인이 의무를 위반하고 이를 구청"
    index["guide-042-0"] = "에 신고하는 과정에서 작성됩니다. \n• 다음 쪽의 다른 내용입니다."
    expected = "• 다운계약서는 임대인이 의무를 위반하고 이를 구청에 신고하는 과정에서 작성됩니다."
    assert find_sentences("guide-041-0", "guide", "다운계약서") == expected
    # 다음 쪽을 인용해도 문장의 처음부터 보여 준다.
    assert find_sentences("guide-042-0", "guide", "다운계약서 구청 신고").startswith(expected)


def test_overlap_and_repeated_heading_are_removed(index):
    index["easylaw-주택임대차-010-0"] = "2.1. 확인\n보증금을 지키려면 등기부를 반드시 먼저"
    index["easylaw-주택임대차-010-1"] = "2.1. 확인\n등기부를 반드시 먼저\n확인해야 합니다(「민법」 제1조)."
    expected = "보증금을 지키려면 등기부를 반드시 먼저 확인해야 합니다(「민법」 제1조)."
    for number in (0, 1):
        found = find_sentences(f"easylaw-주택임대차-010-{number}", "easylaw", "등기부 확인")
        assert found == expected


def test_only_relevant_whole_sentences_are_shown(index):
    other = "• 이 줄은 질문과 관계가 없는 내용을 적은 문장입니다.\n"
    index["guide-020-0"] = other * 10 + "• 확정일자를 받으면 우선변제권이 생깁니다.\n" + other * 10
    found = find_sentences("guide-020-0", "guide", "확정일자를 받으면 우선변제권이 생깁니다.")
    assert "확정일자를 받으면 우선변제권이 생깁니다." in found
    assert found.startswith("•") and found.endswith("니다.")
    assert len(found) <= EXCERPT_LENGTH


def test_long_sentence_is_shown_to_the_end(index):
    sentence = "임차인은 " + "보증금을 돌려받을 때까지 " * 20 + "기다립니다."
    index["guide-020-0"] = sentence
    assert len(sentence) > EXCERPT_LENGTH
    assert find_sentences("guide-020-0", "guide", "보증금") == sentence


def test_date_is_not_split(index):
    index["case-1-이유-0"] = "제목 【이유】\n피고는 1996. 2.\n27. 주민등록을 마쳤다."
    found = find_sentences("case-1-이유-0", "case", "주민등록")
    assert found == "피고는 1996. 2.27. 주민등록을 마쳤다."


def test_short_excerpt_is_kept_when_index_fails(monkeypatch):
    def fail():
        raise RuntimeError

    monkeypatch.setattr(excerpts, "open_collection", fail)
    source = Source(1, "guide", "안내서", None, 3, "짧은 근거…", chunk_id="guide-020-0")
    assert make_source_item(source, "답변").excerpt == "짧은 근거…"


def test_period_inside_quotes_does_not_end_sentence(index):
    text = "여기에서 “그 다음 날부터 효력이 생긴다.”라고 함은 오전 0시부터 생긴다는 뜻입니다."
    index["easylaw-주택임대차-027-0"] = f"2.3. 대항력\n{text}"
    assert find_sentences("easylaw-주택임대차-027-0", "easylaw", "그 다음 날부터 효력") == text


def test_table_page_number_is_removed(index):
    index["guide-002-0"] = "□ 등기사항증명서를 통해 최종확인36| |"
    assert find_sentences("guide-002-0", "guide", "등기") == "□ 등기사항증명서를 통해 최종확인"
