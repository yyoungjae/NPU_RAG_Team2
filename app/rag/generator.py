"""검색된 근거로 답변을 생성하고 출처를 정리한다."""

import logging
import re
from dataclasses import dataclass, field

from langchain_core.language_models import BaseChatModel

from app import config
from app.rag.clients import NpuError, convert_npu_errors
from app.rag.glossary import Term, find_terms
from app.rag.retriever import RetrievedChunk, format_location, tokenize

logger = logging.getLogger(__name__)

# "[1]"과 "[1, 2]"를 모두 읽는다.
CITATION = re.compile(r"([ \t]*)\[\s*(\d+(?:\s*,\s*\d+)*)\s*\]")
# 모델이 정해진 형식 대신 가끔 쓰는 "(자료 7)", "[자료 5, 7]", "(문서 5)"
LOOSE_CITATION = re.compile(
    r"[(\[]\s*(?:자료|문서)\s*(\d+(?:\s*,\s*(?:자료|문서)?\s*\d+)*)\s*[)\]]"
)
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
당신은 전세 계약을 처음 준비하는 사회초년생에게 [자료]의 내용을 쉽게 설명하는 도우미입니다. [자료]에 적힌 내용만 쓰고, 자료에 없는 내용은 알고 있더라도 쓰지 않습니다.

1단계. 답할 수 있는지 판단합니다. 다음 중 하나라도 해당하면 다른 말 없이 {NO_EVIDENCE}만 씁니다.
- 질문의 답이 자료에 없거나, 자료가 비슷한 주제만 다룬다. "자료에 없습니다"라고 설명하지 않는다.
- 현재 금리처럼 자료에 적혀 있지 않은 최신 정보를 묻는다.
- 특정 집이나 지역의 적정한 보증금, 시세, 매매가를 묻는다. 우선변제를 받는 보증금의 한도나 비율은 적정한 보증금이 아니다.
- 전세 계약과 관계없는 질문이다.

2단계. 답할 수 있으면 다음 규칙에 따라 답합니다.
- 질문에서 물은 것에 모두 답한다. 첫 문장에 결론을 쓰고, 보통 2~4문장으로 끝낸다.
- 확인할 것을 물으면 자료에 있는 확인 항목과 주의할 점을 빠뜨리지 않는다. "만약 ~가 있다면"처럼 특정한 경우에 확인할 것도 쓴다. 특히 자료에 신탁등기가 있을 때 확인할 것이 있으면 꼭 쓴다.
- "권한 있는 자"처럼 자료가 누구인지 밝히지 않은 사람을 짐작해서 적지 않는다.
- 문장마다 그 내용이 직접 적힌 자료의 번호를 끝에 [1]처럼 붙인다.
- 법령의 권리나 근거 조문을 말할 때는 (법령) 자료의 번호를 붙인다. 조문 번호는 (법령) 자료를 보고 제○조의○제○항처럼 항까지 쓴다.
- (법령)과 다른 자료의 내용이나 조문 번호가 다르면 (법령)대로 답하고, 어느 자료가 어떻게 다르게 적었는지 한 문장으로 밝힌다.
- 자료에 (확인 메모)가 있고 질문이 그 권리의 근거 조문을 물으면 메모의 차이를 반드시 밝힌다. "메모"라는 말은 쓰지 않고 "안내서 ○쪽은 ~로 적었지만"처럼 쓴다.
- 시점, 기한, 금액은 자료에 적힌 그대로, 시각이 있으면 시각까지 쓴다.
- 법을 모르는 사람도 한 번에 이해할 쉬운 한국어 존댓말로, 짧은 문장으로 쓴다. 제목이나 표는 쓰지 않는다. 자료에 없는 날짜나 금액으로 예를 들지 않는다.
- 할 일의 순서는 다른 곳에서 따로 알려 주므로 답변에 번호를 매긴 단계 목록을 쓰지 않는다.
- 법령의 말투는 풀어 쓴다. 예: 임차인→세입자, 임대인→집주인, "제삼자에 대하여 효력이 생긴다"→"집주인이 바뀌어도 계약을 주장할 수 있다". 대항력, 우선변제권, 근저당권 같은 권리의 이름은 그대로 쓴다.

헷갈리기 쉬운 권리
- 대항력: 주택의 인도와 전입신고로 생긴다. 확정일자와 관계없다.
- 우선변제권: 주택의 인도, 전입신고, 확정일자를 모두 갖추면 생긴다. 우선변제권을 설명할 때는 이사(주택의 인도)와 전입신고도 필요하다고 함께 쓴다. 근거는 {config.LAW_TITLE} 제3조의2제2항이다.
- 확정일자를 받아서 생기는 권리는 우선변제권뿐이다. 확정일자는 이사하기 전에도 계약서만 있으면 받을 수 있다."""

CITATION_REMINDER = (
    "\n\n답변에 자료 번호가 없으면 쓸 수 없습니다. 문장마다 그 내용이 적힌 자료의 번호를 "
    f"[1]처럼 대괄호와 숫자로만 붙이세요. 자료에 답이 없으면 {NO_EVIDENCE}만 쓰세요."
)

STEPS_PROMPT = """\
당신은 전세 계약을 처음 하는 세입자에게 다음에 할 일을 알려 주는 도우미입니다. [질문]과 [답변]을 읽고, 세입자가 실제로 할 일을 [자료]에서 골라 순서대로 2~5줄 적습니다.

- 형식: "1. 할 일: 방법을 알려 주는 문장. [자료 번호]"
- 형식의 예(전세와 관계없는 예): "1. 도서관 회원증 만들기: 신분증을 가지고 가까운 도서관에 방문해 신청하세요. [3]"
- "할 일"은 짧게 쓰고, "방법"에는 [자료]에서 찾은 구체적인 내용을 넣는다. 신고나 신청이면 언제까지, 어디에서, 무엇을 가지고 하는지 쓴다. 서류 확인이면 그 서류의 어느 부분에서 무엇이 있는지 보는지 쓴다. 자료에 없는 내용은 지어내지 않는다.
- 방법은 "~하세요."로 끝나는 한 문장으로 쓴다. "대항력이 생깁니다", "대항력을 확인하세요"처럼 지식을 알려 주는 말은 할 일이 아니다.
- 누구와 계약할지는 짐작하지 말고 자료의 표현("권한 있는 자")을 그대로 쓴다.
- 자료에 장소나 서류가 여러 개 나열되어 있으면 일반인이 가장 쉽게 이용할 한두 개만 고른다. 자료의 문장을 통째로 옮기지 않는다.
- 질문과 직접 이어지는 일만 쓴다. 관계없는 확인 사항은 쓰지 않는다. 줄마다 그 일이 직접 적힌 자료의 번호를 붙인다.
- 먼저 할 일부터 쓴다. [답변]과 어긋나는 일은 쓰지 않는다.
- 법을 모르는 사람도 이해할 쉬운 한국어 존댓말로 쓴다.
- 목록 말고 다른 말은 쓰지 않는다. 자료에 할 일이 없으면 "없음"만 쓴다."""

# 자료가 길면 앞의 지시를 잊고 설명문을 쓰므로 맨 끝에서 다시 알려 준다.
STEPS_REMINDER = """\
[지시]
질문한 세입자가 지금부터 직접 할 일만 "1. 할 일: 방법. [자료 번호]" 형식으로 적으세요. 방법에는 자료에 있는 기한, 장소, 준비물, 볼 곳을 넣고 모든 줄을 "~하세요."로 끝내세요. 권리나 용어의 설명은 쓰지 마세요."""

# 할 일 하나가 시작하는 "1. ". 할 일과 방법을 여러 줄로 나눠 쓰기도 한다.
STEP_START = re.compile(r"(?m)^\s*\d+[.)]\s+")
STEP_LABEL = re.compile(r"(?:^|(?<=\s))[-*•]?\s*\**(?:할 일|방법)\**\s*:\s*")
# 법령에서 옮겨 온 긴 괄호 설명. 할 일에서는 읽기 어려워 뺀다.
LONG_PARENTHESES = re.compile(r"\([^()]{15,}\)")
MAX_STEPS = 5
# 할 일에 쓰인 단어 가운데 인용한 자료에도 있어야 하는 비율
MIN_STEP_OVERLAP = 0.4
# "대항력이 생깁니다", "배당될 수 있음을 확인하세요"처럼 행동이 아닌 줄을 거른다.
ACTION = re.compile(r"세요|시오|해야 합니다|해야 한다")
NOT_ACTION = re.compile(r"(?:[음됨임함짐김]|날|시점)을 (?:확인|기억|알)")
# 법령 말투가 남으면 쉬운 말로 바꾼다. 뒤의 조사가 달라지지 않는 말만 넣는다.
PLAIN_WORDS = (
    ("익일", "다음 날"),
    ("변제받", "돌려받"),
    ("해야 한다.", "해야 합니다."),
    # 안내서는 권한 있는 사람이 누구인지 정해 두지 않았는데 모델이 짐작해 덧붙인다.
    ("권한 있는 자(신탁사)", "권한 있는 자"),
)

# 모델이 "전입신고 후 14일 이내에 주민등록"처럼 기한을 틀리게 적어, 안내서 36쪽과 대조한
# 문장으로 바꾼다. 신고한 다음 날부터 대항력이 생긴다는 내용도 같은 쪽에 있다.
MOVE_IN_REPORT = re.compile(r"전입\s?신고|주민등록을 마")
MOVE_IN_REPORT_EVIDENCE = "이사한 날부터 14일 이내"
MOVE_IN_REPORT_STEP = (
    "전입신고: 이사한 날부터 14일 안에 새 주소지의 주민센터나 정부24에서 하세요. "
    "대항력은 신고한 다음 날부터 생기므로 이사한 날 바로 하는 것이 좋습니다."
)

SOURCE_KINDS = {"law": "법령", "guide": "안내서", "case": "판례", "easylaw": "해설"}

# 팀이 원문을 대조해 확인한 안내서와 법령의 차이(PRD 8장). 모델이 스스로 찾지 못해
# 해당 자료에 메모로 붙이고, 그래도 답변에서 빠지면 직접 덧붙인다.
# (안내서 인쇄 쪽번호, 안내서의 표기, 현행 법령의 표기, 메모)
KNOWN_DIFFERENCES = (
    (
        22,
        "제3조 제2항",
        "제3조의2제2항",
        "(확인 메모: 안내서 22쪽은 우선변제권의 근거를 제3조 제2항으로 적었지만, "
        "현행 법령의 근거는 제3조의2제2항이다.)",
    ),
)


@dataclass(frozen=True)
class Answer:
    text: str
    grounded: bool
    sources: list["Source"]
    next_steps: list[str] = field(default_factory=list)
    terms: list[Term] = field(default_factory=list)


@dataclass(frozen=True)
class Source:
    """화면에 표시할 출처. 모델이 쓴 문장이 아니라 청크의 메타데이터로 만든다."""

    id: int
    type: str
    title: str
    article: str | None
    page: int | None
    excerpt: str
    # 근거를 넓혀 보여 줄 때 쓰는 인용한 청크의 본문. 응답에는 넣지 않는다.
    chunk_text: str = field(default="", repr=False)
    chunk_id: str = ""
    # 생활법령의 주제 번호(예: "2.3.1"). 다른 자료는 None.
    topic: str | None = None


def find_known_difference(chunk: RetrievedChunk) -> str:
    """법령과 다르다고 확인된 안내서 청크면 메모를, 아니면 빈 문자열을 반환한다."""
    if chunk.metadata["type"] == "guide":
        for page, wording, _, memo in KNOWN_DIFFERENCES:
            if chunk.metadata.get("printed_page") == page and wording in chunk.text:
                return memo
    return ""


def add_known_difference(
    question: str, answer: str, chunks: list[RetrievedChunk]
) -> str:
    """근거 조문을 묻는 질문의 답변에 확인된 차이가 빠졌으면 덧붙인다."""
    if not re.search(r"조문|근거|몇 조|법령", question):
        return answer
    for number, chunk in enumerate(chunks, start=1):
        if not find_known_difference(chunk):
            continue
        for page, wording, correct, _ in KNOWN_DIFFERENCES:
            if chunk.metadata["printed_page"] != page or correct not in answer:
                continue
            if wording.replace(" ", "") in answer.replace(" ", ""):
                continue
            return (
                f"{answer}\n\n안내서 {page}쪽은 근거를 {wording}으로 적었지만, "
                f"현행 법령의 근거는 {correct}입니다. [{number}]"
            )
    return answer


def add_missing_condition(
    question: str, answer: str, chunks: list[RetrievedChunk]
) -> str:
    """확정일자만 받으면 우선변제권이 생긴다고 오해할 답변이면 나머지 조건을 덧붙인다."""
    if "확정일자" not in question or not re.search(r"(?<!최)우선변제권", answer):
        return answer
    if "전입신고" in answer or "주민등록" in answer:
        return answer
    for number, chunk in enumerate(chunks, start=1):
        text = re.sub(r"\s", "", chunk.text)
        # 세 조건이 우선변제권의 조건으로 함께 적힌 자료만 근거로 쓴다.
        if (
            "우선변제권" in text
            and re.search(r"전입신고|주민등록", text)
            and re.search(r"(?:대항력|대항요건)[^.]{0,60}확정일자", text)
        ):
            return (
                f"{answer}\n\n다만 확정일자만으로는 부족하고, "
                f"이사(주택의 인도)와 전입신고도 마쳐야 우선변제권이 생깁니다. [{number}]"
            )
    return answer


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
    human = f"[자료]\n{format_context(chunks)}\n\n[질문]\n{question}"
    raw = call_llm(SYSTEM_PROMPT, human, llm)
    if NO_EVIDENCE in raw or link_sources(raw, chunks)[1]:
        return raw
    # 답은 했는데 쓸 수 있는 자료 번호가 없으면 버리기 전에 한 번만 다시 만든다.
    logger.warning("답변에 자료 번호가 없어 다시 만듭니다.")
    return call_llm(SYSTEM_PROMPT, human + CITATION_REMINDER, llm)


def call_llm(system: str, human: str, llm: BaseChatModel) -> str:
    messages = [("system", system), ("human", human)]
    with convert_npu_errors():
        response = llm.invoke(messages)
    if response.response_metadata.get("finish_reason") == "length":
        raise NpuError("답변이 길이 제한에 걸려 중간에 잘렸습니다.")
    return normalize_citations(response.text.strip())


def normalize_citations(text: str) -> str:
    """"(자료 7)"을 "[7]"로 바꾼다. 검색 결과에 있는 번호인지는 link_sources가 확인한다."""
    return LOOSE_CITATION.sub(
        lambda match: f"[{', '.join(re.findall(r'[0-9]+', match[1]))}]", text
    )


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


def find_topic(chunk: RetrievedChunk) -> str | None:
    """생활법령 청크의 첫 줄("2.3.1. 대항력 및 우선변제권 취득")에서 주제 번호를 읽는다."""
    match = re.match(r"\d\.\d\.\d(?=\. )", chunk.text)
    return match[0] if match and chunk.metadata["type"] == "easylaw" else None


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
                chunk_text=chunk.text,
                chunk_id=chunk.id,
                topic=find_topic(chunk),
            )
        )
    return linked, sources


def is_supported(step: str, chunks: list[RetrievedChunk]) -> bool:
    """할 일의 단어가 인용한 자료에 충분히 나오는지 확인한다. 인용이 없으면 False."""
    cited = [
        chunks[int(number) - 1].text
        for match in CITATION.finditer(step)
        for number in match[2].split(",")
        if 1 <= int(number) <= len(chunks)
    ]
    words = set(tokenize(CITATION.sub("", step)))
    found = words & set(tokenize("\n".join(cited)))
    return bool(words) and len(found) / len(words) >= MIN_STEP_OVERLAP


def clean_step(text: str) -> str:
    text = LONG_PARENTHESES.sub("", STEP_LABEL.sub("", text))
    return re.sub(r"\s+", " ", text.replace("**", "")).strip()


def fix_move_in_report(steps: list[str], chunks: list[RetrievedChunk]) -> list[str]:
    """전입신고를 하라는 줄을 확인된 문장 하나로 바꾼다."""
    evidence = None
    for number, chunk in enumerate(chunks, start=1):
        # 글자 사이의 줄바꿈과 띄어쓰기를 무시하고 찾는다.
        text = re.sub(r"\s", "", chunk.text)
        if chunk.metadata["type"] == "guide" and (
            re.sub(r"\s", "", MOVE_IN_REPORT_EVIDENCE) in text
        ):
            evidence = number
            break
    fixed = []
    for step in steps:
        # 확정일자나 등기 확인처럼 전입신고와 함께 하는 다른 일은 그대로 둔다.
        is_report = MOVE_IN_REPORT.search(step) and not re.search(r"확정일자|등기|잔금", step)
        if is_report and evidence:
            step = f"{MOVE_IN_REPORT_STEP} [{evidence}]"
        elif is_report and "14일" in step and "이사한 날" not in step:
            continue
        if step not in fixed:
            fixed.append(step)
    return fixed


def generate_next_steps(
    question: str, answer: str, chunks: list[RetrievedChunk], llm: BaseChatModel
) -> list[str]:
    """답변 다음에 할 일. 근거가 맞지 않는 줄은 빼고, 호출에 실패하면 빈 목록이다."""
    human = (
        f"[자료]\n{format_context(chunks)}\n\n[질문]\n{question}\n\n"
        f"[답변]\n{answer}\n\n{STEPS_REMINDER}"
    )
    try:
        raw = call_llm(STEPS_PROMPT, human, llm)
    except NpuError as error:
        # 할 일을 못 만들어도 이미 만든 답변은 보여 준다.
        logger.warning("할 일을 만들지 못했습니다: %s", error)
        return []
    steps = [clean_step(part) for part in STEP_START.split(raw)[1:]]
    steps = [
        step
        for step in steps
        if ACTION.search(step)
        and not NOT_ACTION.search(step)
        and is_supported(step, chunks)
    ]
    return fix_move_in_report(steps, chunks)[:MAX_STEPS]


def answer_question(
    question: str,
    chunks: list[RetrievedChunk],
    llm: BaseChatModel,
    steps_llm: BaseChatModel | None = None,
) -> Answer:
    """근거가 있으면 답변과 출처를, 없으면 "확인 필요" 안내를 반환한다.

    steps_llm이 있으면 답변 다음에 할 일도 만든다.
    """
    no_evidence = Answer(NO_EVIDENCE_ANSWER, grounded=False, sources=[])
    if not chunks:
        return no_evidence
    raw = generate_answer(question, chunks, llm)
    text, sources = link_sources(raw, chunks)
    # 인용이 하나도 없는 답변은 확인할 수 없으므로 보여 주지 않는다.
    if NO_EVIDENCE in raw or not sources:
        return no_evidence
    raw = add_missing_condition(question, raw, chunks)
    raw = add_known_difference(question, raw, chunks)
    text, sources = link_sources(raw, chunks)
    # 근거 번호를 다시 매기기 전의 답변을 넘겨야 자료 번호와 맞는다.
    steps = generate_next_steps(question, raw, chunks, steps_llm) if steps_llm else []
    # 답변과 할 일의 번호가 이어지도록 합쳐서 번호를 매긴 뒤 다시 나눈다.
    if steps:
        separator = "\n---할 일---\n"
        linked, sources = link_sources(raw + separator + "\n".join(steps), chunks)
        text, _, rest = linked.partition(separator)
        text, steps = text.strip(), rest.splitlines()
    return Answer(
        use_plain_words(text),
        grounded=True,
        sources=sources,
        next_steps=[use_plain_words(step) for step in steps],
        terms=find_terms("\n".join([text, *steps])),
    )


def use_plain_words(text: str) -> str:
    for hard, easy in PLAIN_WORDS:
        text = text.replace(hard, easy)
    return text
