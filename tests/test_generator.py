import pytest
from langchain_core.language_models import FakeListChatModel, GenericFakeChatModel
from langchain_core.messages import AIMessage
from openai import OpenAIError

from app import config
from app.rag.clients import NpuError
from app.rag.generator import (
    EXCERPT_LENGTH,
    NO_EVIDENCE,
    answer_question,
    format_context,
    generate_answer,
    link_sources,
    make_excerpt,
)
from app.rag.retriever import RetrievedChunk

LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조"}
GUIDE = {"type": "guide", "title": "안내서", "printed_page": 22, "pdf_page": 24}
CHECKLIST = {"type": "guide", "title": "안내서 (앞부분 체크리스트)", "pdf_page": 1}
CHUNKS = [
    RetrievedChunk(str(n), f"본문{n}", metadata, 0.1)
    for n, metadata in enumerate((LAW, GUIDE, CHECKLIST), start=1)
]


class RecordingLLM(FakeListChatModel):
    seen: list = []

    def _call(self, messages, *args, **kwargs):
        self.seen.append(messages)
        return super()._call(messages, *args, **kwargs)


class FailingLLM(FakeListChatModel):
    def _call(self, *args, **kwargs):
        raise OpenAIError("비밀 내용")


def test_context_numbers_follow_search_order():
    assert format_context(CHUNKS) == (
        "[1] (법령) 주택임대차보호법 제3조\n본문1\n\n"
        "[2] (안내서) 안내서 22쪽\n본문2\n\n"
        "[3] (안내서) 안내서 (앞부분 체크리스트)\n본문3"
    )


def test_generate_sends_context_and_question():
    llm = RecordingLLM(responses=["\n\n다음 날부터 생깁니다. [1]\n"])
    answer = generate_answer("대항력은 언제 생기나요?", CHUNKS, llm)
    assert answer == "다음 날부터 생깁니다. [1]"
    [[system, human]] = llm.seen
    assert system.type == "system"
    assert format_context(CHUNKS) in human.content
    assert human.content.endswith("대항력은 언제 생기나요?")


def test_generate_converts_npu_errors():
    with pytest.raises(NpuError) as caught:
        generate_answer("질문", CHUNKS, FailingLLM(responses=[""]))
    assert "비밀 내용" not in str(caught.value)


def test_sources_come_from_metadata():
    case = {"type": "case", "title": "대법원 1998. 10. 2. 98다28879 (배당이의)"}
    easylaw = {"type": "easylaw", "title": "생활법령", "printed_page": 26, "section": "1."}
    chunks = CHUNKS + [
        RetrievedChunk("4", "본문4", case, 0.1),
        RetrievedChunk("5", "본문5", easylaw, 0.1),
    ]
    _, sources = link_sources("답 [1][2][3][4][5]", chunks)
    assert [(s.id, s.type, s.title, s.article, s.page) for s in sources] == [
        (1, "law", config.LAW_TITLE, "제3조", None),
        (2, "guide", "안내서", None, 22),
        (3, "guide", "안내서 (앞부분 체크리스트)", None, None),
        (4, "case", case["title"], None, None),
        (5, "easylaw", "생활법령", None, 26),
    ]
    assert sources[1].excerpt == "본문2"


def test_unknown_citations_are_removed_and_rest_renumbered():
    answer, sources = link_sources(
        "첫 문장 [3][99]. 둘째 문장 [0]. 셋째 문장[1, 3, 7]. 넷째 문장 [4].", CHUNKS
    )
    assert answer == "첫 문장 [1]. 둘째 문장. 셋째 문장[2][1]. 넷째 문장."
    assert [(s.id, s.title) for s in sources] == [
        (1, "안내서 (앞부분 체크리스트)"),
        (2, config.LAW_TITLE),
    ]


@pytest.mark.parametrize("answer", ["인용이 없습니다.", "없는 번호입니다. [13]"])
def test_no_valid_citation_gives_no_sources(answer):
    linked, sources = link_sources(answer, CHUNKS)
    assert sources == []
    assert "[" not in linked


def test_excerpt_starts_at_relevant_part_and_is_short():
    text = (
        "제3조의2(보증금의 회수)\n① 집행권원에 따라 경매를 신청하는 경우\n② 확정일자를 갖춘 임\n"
        "차인은 우선하여 변제받을 권리가 있다. " + "그 밖의 내용이다. " * 30
    )
    excerpt = make_excerpt(text, "확정일자를 갖추면 우선하여 변제받습니다.")
    assert excerpt.startswith("…② 확정일자를 갖춘 임차인은 우선하여")
    assert excerpt.endswith("…")
    assert len(excerpt) <= EXCERPT_LENGTH + 2
    assert make_excerpt("짧은 본문", "관계없음") == "짧은 본문"


def test_excerpt_keeps_neighboring_evidence():
    text = "앞 내용이다. " * 30 + "다음 날부터 효력이 생긴다. 전입신고를 한 때로 본다."
    excerpt = make_excerpt(text, "전입신고를 한 다음 날부터 효력이 생깁니다.")
    assert "다음 날부터 효력이 생긴다. 전입신고를 한 때로 본다." in excerpt


def test_grounded_answer():
    llm = FakeListChatModel(responses=["다음 날부터 생깁니다 [2]."])
    result = answer_question("질문", CHUNKS, llm)
    assert result.grounded is True
    assert result.text == "다음 날부터 생깁니다 [1]."
    assert [source.page for source in result.sources] == [22]


@pytest.mark.parametrize(
    "response",
    [
        NO_EVIDENCE,
        f"{NO_EVIDENCE} 5천만원 정도입니다. [1]",
        "5천만원이 적정합니다.",
        "5천만원이 적정합니다. [99]",
        "",
    ],
)
def test_ungrounded_answers_are_replaced(response):
    result = answer_question("질문", CHUNKS, FakeListChatModel(responses=[response]))
    assert result.grounded is False
    assert result.sources == []
    assert "확인 필요" in result.text
    assert "5천만원" not in result.text


def test_no_chunks_skips_llm():
    llm = RecordingLLM(responses=["답 [1]"], seen=[])
    result = answer_question("질문", [], llm)
    assert (result.grounded, result.sources, llm.seen) == (False, [], [])


def test_known_difference_is_added_only_to_matching_guide_chunk():
    wording = "우선변제권은 확정일자를 갖추면 생깁니다(제3조 제2항)."
    matching = RetrievedChunk("1", wording, GUIDE, 0.1)
    other_page = RetrievedChunk("2", wording, GUIDE | {"printed_page": 23}, 0.1)
    law = RetrievedChunk("3", wording, LAW, 0.1)
    fixed_guide = RetrievedChunk("4", "제3조의2제2항", GUIDE, 0.1)
    assert format_context([matching]).endswith("현행 법령의 근거는 제3조의2제2항이다.)")
    assert "확인 메모" not in format_context([other_page, law, fixed_guide])
    # 메모는 원문이 아니므로 출처의 원문 일부에 나오면 안 된다.
    _, [source] = link_sources("제3조의2제2항입니다 [1]", [matching])
    assert source.excerpt == wording


def test_truncated_answer_is_error():
    message = AIMessage("중간에 잘린 [1]", response_metadata={"finish_reason": "length"})
    with pytest.raises(NpuError):
        answer_question("질문", CHUNKS, GenericFakeChatModel(messages=iter([message])))


def test_source_list_written_by_model_is_removed():
    answer, sources = link_sources(
        "다음 날부터 생깁니다 [2].\n\n[1] (법령) 주택임대차보호법 제3조  \n- [2] (안내서) 안내서 22쪽",
        CHUNKS,
    )
    assert answer == "다음 날부터 생깁니다 [1]."
    assert [source.page for source in sources] == [22]
