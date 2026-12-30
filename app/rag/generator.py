"""검색된 근거로 답변을 생성하고 출처를 정리한다."""

import re
from dataclasses import dataclass

from langchain_core.language_models import BaseChatModel

from app import config
from app.rag.clients import NpuError, convert_npu_errors
from app.rag.retriever import RetrievedChunk, format_location, tokenize

# "[1]"과 "[1, 2]"를 모두 읽는다.
CITATION = re.compile(r"([ \t]*)\[\s*(\d+(?:\s*,\s*\d+)*)\s*\]")
# 모델이 답변 끝에 직접 적은 "[1] (법령) 주택임대차보호법 제3조" 같은 줄
SOURCE_LINE = re.compile(r"(?m)^[ \t]*[-*]?[ \t]*\[\d+\][ \t]*\((?:법령|안내서|판례|해설)\).*$")
# 원문을 재배포하지 않도록 근거 확인에 필요한 만큼만 보여 준다.
EXCERPT_LENGTH = 200

# 자료로 답할 수 없을 때 모델이 답변 대신 쓰는 표시
NO_EVIDENCE = "[근거 없음]"
NO_EVIDENCE_ANSWER = (
    "제공된 안내서와 법령에서 근거를 찾지 못했습니다. "
    "확인 필요: 공인중개사나 관련 기관에 문의해 주세요."
)

SYSTEM_PROMPT = f"""\
당신은 전세 계약을 처음 준비하는 사회초년생에게 [자료]의 내용을 설명하는 도우미입니다. [자료]에 적힌 내용만 쓰고, 자료에 없는 내용은 알고 있더라도 쓰지 않습니다. 법률 용어를 몰라도 이해할 수 있게, 쉬운 말로 먼저 설명하고 법률 용어와 조문 번호는 그 뒤에 붙입니다.

1단계. 답할 수 있는지 판단합니다. 다음 중 하나라도 해당하면 다른 말 없이 {NO_EVIDENCE}만 씁니다.
- 질문의 답이 자료에 없거나, 자료가 비슷한 주제만 다룬다. "자료에 없습니다"라고 설명하지 않는다.
- 현재 금리처럼 자료에 적혀 있지 않은 최신 정보를 묻는다.
- 특정 집이나 지역의 적정한 보증금, 시세, 매매가를 묻는다. 우선변제를 받는 보증금의 한도나 비율은 적정한 보증금이 아니다.
- 전세 계약과 관계없는 질문이다.

2단계. 답할 수 있으면 다음 규칙에 따라 답합니다.
- 질문에서 물은 것에 모두 답한다. 첫 문장에 결론을 쓰고, 보통 2~4문장으로 끝낸다.
- 확인할 것을 물으면 자료에 있는 확인 항목과 주의할 점을 빠뜨리지 않는다.
- 문장마다 그 내용이 직접 적힌 자료의 번호를 끝에 [1]처럼 붙인다.
- 법령의 권리나 근거 조문을 말할 때는 (법령) 자료의 번호를 붙인다. 조문 번호는 (법령) 자료를 보고 제○조의○제○항처럼 항까지 쓴다.
- (법령)과 다른 자료의 내용이나 조문 번호가 다르면 (법령)대로 답하고, 어느 자료가 어떻게 다르게 적었는지 한 문장으로 밝힌다.
- 자료에 (확인 메모)가 있고 질문이 그 권리의 근거 조문을 물으면 메모의 차이를 반드시 밝힌다. "메모"라는 말은 쓰지 않고 "안내서 ○쪽은 ~로 적었지만"처럼 쓴다.
- 시점, 기한, 금액은 자료에 적힌 그대로, 시각이 있으면 시각까지 쓴다.
- 쉬운 한국어 존댓말로 쓴다. 제목이나 표는 쓰지 않는다.

헷갈리기 쉬운 권리
- 대항력: 주택의 인도와 전입신고로 생긴다. 확정일자와 관계없다.
- 우선변제권: 주택의 인도, 전입신고, 확정일자를 모두 갖추면 생긴다. 근거는 {config.LAW_TITLE} 제3조의2제2항이다.
- 확정일자를 받아서 생기는 권리는 우선변제권뿐이다."""

SOURCE_KINDS = {"law": "법령", "guide": "안내서", "case": "판례", "easylaw": "해설"}

# 팀이 원문을 대조해 확인한 안내서와 법령의 차이(PRD 8장). 모델이 스스로 찾지 못해
# 해당 자료에 메모로 붙인다. (안내서 인쇄 쪽번호, 안내서의 표기, 메모)
KNOWN_DIFFERENCES = (
    (
        22,
        "제3조 제2항",
        "(확인 메모: 안내서 22쪽은 우선변제권의 근거를 제3조 제2항으로 적었지만, "
        "현행 법령의 근거는 제3조의2제2항이다.)",
    ),
)


@dataclass(frozen=True)
class Answer:
    text: str
    grounded: bool
    sources: list["Source"]


@dataclass(frozen=True)
class Source:
    """화면에 표시할 출처. 모델이 쓴 문장이 아니라 청크의 메타데이터로 만든다."""

    id: int
    type: str
    title: str
    article: str | None
    page: int | None
    excerpt: str


def find_known_difference(chunk: RetrievedChunk) -> str:
    """법령과 다르다고 확인된 안내서 청크면 메모를, 아니면 빈 문자열을 반환한다."""
    if chunk.metadata["type"] == "guide":
        for page, wording, memo in KNOWN_DIFFERENCES:
            if chunk.metadata.get("printed_page") == page and wording in chunk.text:
                return memo
    return ""


def format_context(chunks: list[RetrievedChunk]) -> str:
    """청크마다 1부터 번호를 붙인다. 이 번호가 답변의 인용 번호가 된다."""
    parts = []
    for number, chunk in enumerate(chunks, start=1):
        meta = chunk.metadata
        source = f"{meta['title']} {format_location(meta)}".strip()
        part = f"[{number}] ({SOURCE_KINDS[meta['type']]}) {source}\n{chunk.text}"
        if memo := find_known_difference(chunk):
            part += f"\n{memo}"
        parts.append(part)
    return "\n\n".join(parts)


def generate_answer(
    question: str, chunks: list[RetrievedChunk], llm: BaseChatModel
) -> str:
    """인용 번호가 붙은 답변을 반환한다. 호출에 실패하면 NpuError."""
    messages = [
        ("system", SYSTEM_PROMPT),
        ("human", f"[자료]\n{format_context(chunks)}\n\n[질문]\n{question}"),
    ]
    with convert_npu_errors():
        response = llm.invoke(messages)
    if response.response_metadata.get("finish_reason") == "length":
        raise NpuError("답변이 길이 제한에 걸려 중간에 잘렸습니다.")
    return response.text.strip()


def make_excerpt(text: str, answer: str) -> str:
    """청크에서 답변과 가장 관련 있는 곳부터 짧게 잘라 낸다."""
    # PDF는 단어 중간에서도 줄이 바뀌므로, 제목 줄과 목록 앞에서만 띄어 쓴다.
    text = text.strip().replace("\n", " ", 1)
    text = re.sub(r"\n(?=[•∙☑①-⑳]|- |\d+\. )", " ", text).replace("\n", "")
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?=[•∙☑①-⑳])|(?<=다\.)", text)
    starts = [sum(len(part) for part in parts[:i]) for i in range(len(parts))]
    words = set(tokenize(answer))
    overlaps = [
        len(words & set(tokenize(text[start : start + EXCERPT_LENGTH])))
        for start in starts
    ]
    # 답변과 겹치는 단어가 가장 많은 구간. 같으면 관계없는 앞부분이 적은 뒤쪽을 고른다.
    best = max(overlaps)
    start = max(s for s, overlap in zip(starts, overlaps) if overlap == best) if best else 0
    excerpt = text[start : start + EXCERPT_LENGTH].strip()
    prefix = "…" if start > 0 else ""
    suffix = "…" if start + EXCERPT_LENGTH < len(text) else ""
    return prefix + excerpt + suffix


def link_sources(answer: str, chunks: list[RetrievedChunk]) -> tuple[str, list[Source]]:
    """인용 번호를 나온 순서대로 1부터 다시 매기고 출처 목록을 만든다.

    검색 결과에 없는 번호는 답변에서도 지운다.
    """
    # 출처는 청크의 메타데이터로 따로 보여 주므로 모델이 적은 목록은 지운다.
    answer = SOURCE_LINE.sub("", answer)
    new_ids: dict[int, int] = {}

    def renumber(match: re.Match) -> str:
        numbers = [int(number) for number in match[2].split(",")]
        valid = [number for number in numbers if 1 <= number <= len(chunks)]
        for number in valid:
            new_ids.setdefault(number, len(new_ids) + 1)
        if not valid:
            return ""
        return match[1] + "".join(f"[{new_ids[number]}]" for number in valid)

    linked = CITATION.sub(renumber, answer).strip()
    sources = []
    for number, new_id in new_ids.items():
        chunk = chunks[number - 1]
        sources.append(
            Source(
                id=new_id,
                type=chunk.metadata["type"],
                title=chunk.metadata["title"],
                article=chunk.metadata.get("article"),
                page=chunk.metadata.get("printed_page"),
                excerpt=make_excerpt(chunk.text, linked),
            )
        )
    return linked, sources


def answer_question(
    question: str, chunks: list[RetrievedChunk], llm: BaseChatModel
) -> Answer:
    """근거가 있으면 답변과 출처를, 없으면 "확인 필요" 안내를 반환한다."""
    no_evidence = Answer(NO_EVIDENCE_ANSWER, grounded=False, sources=[])
    if not chunks:
        return no_evidence
    raw = generate_answer(question, chunks, llm)
    text, sources = link_sources(raw, chunks)
    # 인용이 하나도 없는 답변은 확인할 수 없으므로 보여 주지 않는다.
    if NO_EVIDENCE in raw or not sources:
        return no_evidence
    return Answer(text, grounded=True, sources=sources)
