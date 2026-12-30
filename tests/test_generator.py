import pytest
from langchain_core.language_models import FakeListChatModel, GenericFakeChatModel
from langchain_core.messages import AIMessage
from openai import OpenAIError

from app import config
from app.rag.clients import NpuError
from app.rag.generator import (
    EXCERPT_LENGTH,
    MOVE_IN_REPORT_STEP,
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


STEP_CHUNKS = [
    RetrievedChunk("1", "본문", LAW, 0.1),
    RetrievedChunk("2", "이사 후 주민센터에서 전입신고를 한다.", GUIDE, 0.1),
    RetrievedChunk("3", "등기사항증명서를 발급받아 근저당권을 확인한다.", CHECKLIST, 0.1),
]


def answer_with_steps(steps, answer="전입신고를 하면 대항력이 생깁니다. [2]"):
    llm = FakeListChatModel(responses=[answer])
    return answer_question("질문", STEP_CHUNKS, llm, FakeListChatModel(responses=[steps]))


def test_next_steps_share_citation_numbers_with_answer():
    result = answer_with_steps(
        "1. 등기사항증명서를 발급받아 확인하세요. [3]\n2. 주민센터에서 전입신고를 하세요. [2]"
    )
    assert result.text == "전입신고를 하면 대항력이 생깁니다. [1]"
    assert result.next_steps == [
        "등기사항증명서를 발급받아 확인하세요. [2]",
        "주민센터에서 전입신고를 하세요. [1]",
    ]
    assert [source.id for source in result.sources] == [1, 2]
    assert [term.term for term in result.terms] == ["전입신고", "대항력", "등기사항증명서"]


@pytest.mark.parametrize(
    "step",
    [
        "1. 주민센터에서 전입신고를 하세요.",
        "1. 주민센터에서 전입신고를 하세요. [9]",
        "1. 주민센터에서 전입신고를 하세요. [3]",
        "1. 이사 후 주민센터에서 전입신고가 됩니다. [2]",
        "1. 이사한 날 전입신고를 할 수 있음을 확인하세요. [2]",
        "1. 주민센터에서 전입신고가 가능함을 확인하세요. [2]",
        "1. 주민센터에서 전입신고를 한 날을 확인하세요. [2]",
        "없음",
        "",
    ],
)
def test_steps_without_evidence_or_action_are_dropped(step):
    result = answer_with_steps(step)
    assert result.grounded is True
    assert result.next_steps == []
    assert [source.id for source in result.sources] == [1]


def test_answer_survives_failed_steps():
    llm = FakeListChatModel(responses=["다음 날부터 생깁니다. [2]"])
    result = answer_question("질문", STEP_CHUNKS, llm, FailingLLM(responses=[""]))
    assert (result.text, result.next_steps) == ("다음 날부터 생깁니다. [1]", [])


def test_ungrounded_answer_skips_steps():
    steps_llm = RecordingLLM(responses=["1. 하세요. [1]"], seen=[])
    llm = FakeListChatModel(responses=[NO_EVIDENCE])
    result = answer_question("질문", STEP_CHUNKS, llm, steps_llm)
    assert (result.next_steps, result.terms, steps_llm.seen) == ([], [], [])


def test_legal_wording_is_replaced():
    llm = FakeListChatModel(responses=["익일부터 우선 변제받을 우선변제권이 생깁니다. [1]"])
    result = answer_question("질문", CHUNKS, llm)
    assert result.text == "다음 날부터 우선 돌려받을 우선변제권이 생깁니다. [1]"


@pytest.mark.parametrize(
    ("question", "answer", "is_added"),
    [
        ("근거 조문은 무엇인가요?", "제3조의2제2항입니다. [1]", True),
        ("근거 조문은 무엇인가요?", "제3조의2제2항입니다. 안내서는 제3조제2항입니다. [1]", False),
        ("근거 조문은 무엇인가요?", "제3조제1항입니다. [1]", False),
        ("어떤 권리가 생기나요?", "제3조의2제2항에 따라 생깁니다. [1]", False),
    ],
)
def test_known_difference_is_added_when_answer_misses_it(question, answer, is_added):
    guide = RetrievedChunk("2", "효력이 발생합니다(제3조 제2항).", GUIDE, 0.1)
    llm = FakeListChatModel(responses=[answer])
    result = answer_question(question, [CHUNKS[0], guide], llm)
    assert ("안내서 22쪽은 근거를 제3조 제2항으로" in result.text) == is_added
    assert [source.page for source in result.sources] == ([None, 22] if is_added else [None])


@pytest.mark.parametrize(
    "steps",
    [
        "1. 전입신고: 주민센터에서 하세요. [2]",
        "1. **전입신고**: 주민센터에서 하세요. [2]  \n",
        "1. 할 일: 전입신고:\n   방법: 주민센터에서 하세요. [2]",
        "1. 전입신고:\n   - 방법: 주민센터에서 하세요. [2]",
        "1. 전입신고: 주민센터(시와 군과 구의 출장소를 모두 포함한다)에서 하세요. [2]",
    ],
)
def test_step_formats_are_normalized(steps):
    assert answer_with_steps(steps).next_steps == ["전입신고: 주민센터에서 하세요. [1]"]


def test_move_in_report_uses_checked_sentence():
    guide = RetrievedChunk("2", "이사한 날부터 14일 이내\n에 전입신고와 주민등록, 확정일자 신청", GUIDE, 0.1)
    steps_llm = FakeListChatModel(
        responses=[
            "1. 전입신고를 하세요. [2]\n"
            "2. 전입신고를 한 날부터 14일 이내에 주민등록을 마치세요. [2]\n"
            "3. 전입신고와 함께 확정일자를 신청하세요. [2]"
        ]
    )
    llm = FakeListChatModel(responses=["생깁니다. [1]"])
    result = answer_question("질문", [CHUNKS[0], guide], llm, steps_llm)
    assert result.next_steps == [
        f"{MOVE_IN_REPORT_STEP} [2]",
        "전입신고와 함께 확정일자를 신청하세요. [2]",
    ]


def test_wrong_move_in_deadline_is_dropped_without_guide():
    step = "1. 전입신고를 한 날부터 14일 이내에 주민센터에서 하세요. [2]"
    assert answer_with_steps(step).next_steps == []


def test_topic_is_read_only_from_easylaw():
    text = "2.3.1. 대항력 및 우선변제권 취득\n대항력은 다음 날부터 생깁니다."
    easylaw = RetrievedChunk("1", text, GUIDE | {"type": "easylaw"}, 0.1)
    guide = RetrievedChunk("2", text, GUIDE, 0.1)
    _, sources = link_sources("답 [1][2]", [easylaw, guide])
    assert [source.topic for source in sources] == ["2.3.1", None]


@pytest.mark.parametrize("citation", ["(자료 2)", "[자료 2]", "(자료 2, 자료 1)", "(문서 2)"])
def test_loose_citation_format_is_accepted(citation):
    llm = RecordingLLM(responses=[f"다음 날부터 생깁니다 {citation}."], seen=[])
    result = answer_question("질문", CHUNKS, llm)
    assert result.grounded is True
    assert result.sources[0].page == 22
    assert "자료" not in result.text
    assert len(llm.seen) == 1


def test_answer_without_citation_is_retried_once():
    llm = RecordingLLM(responses=["다음 날부터 생깁니다.", "다음 날부터 생깁니다 [2]."], seen=[])
    result = answer_question("질문", CHUNKS, llm)
    assert (result.grounded, result.text) == (True, "다음 날부터 생깁니다 [1].")
    assert len(llm.seen) == 2

    llm = RecordingLLM(responses=["생깁니다.", "생깁니다 [99].", "생깁니다 [2]."], seen=[])
    assert answer_question("질문", CHUNKS, llm).grounded is False
    assert len(llm.seen) == 2


def test_no_evidence_is_not_retried():
    llm = RecordingLLM(responses=[NO_EVIDENCE, "생깁니다 [2]."], seen=[])
    assert answer_question("질문", CHUNKS, llm).grounded is False
    assert len(llm.seen) == 1


def test_missing_condition_of_priority_right_is_added():
    text = "우선변제권은 대항력(전입신고+주택의 점유)에 확정일자를 갖추게 되면 효력이 발생합니다."
    chunks = [CHUNKS[0], RetrievedChunk("2", text, GUIDE, 0.1)]

    def ask(question, response, found=chunks):
        return answer_question(question, found, FakeListChatModel(responses=[response])).text

    short = "우선변제권이 생깁니다 [1]."
    question = "확정일자를 받으면 어떤 권리가 생기나요?"
    assert ask(question, short).endswith("전입신고도 마쳐야 우선변제권이 생깁니다. [2]")
    complete = "이사와 전입신고도 마치면 우선변제권이 생깁니다 [1]."
    assert ask(question, complete) == complete
    # 근거 자료가 없거나 확정일자를 묻지 않았으면 덧붙이지 않는다.
    assert ask(question, short, CHUNKS) == short
    assert ask("질문", short) == short
