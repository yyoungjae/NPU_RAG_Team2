"""안내서, 생활법령, 판례에서 근거가 된 문장을 중간에 끊지 않고 골라낸다.

원문을 재배포하지 않도록 전체가 아니라 답변과 관련 있는 문장 몇 개만 고른다.
"""

import re
from dataclasses import dataclass

from app.rag.retriever import open_collection, tokenize

# 문장을 이 길이까지 담는다. 한 문장이 더 길면 그 문장만 끝까지 보여 준다.
EXCERPT_LENGTH = 200
BULLET = re.compile(r"[•∙☑※①-⑳]|- |\d{1,2}\. |\[\d\]|Q\. |참조조문|\d-\d |√|☞|□")
# "…합니다.", "…합니다(「민법」 제652조).", "…인가요?". 따옴표 안의 마침표는 문장 끝이 아니다.
SENTENCE_END = re.compile(
    r"(?:(?:[다요음함]|[다요]\s?[(\[][^.]*(?:\.[^.]+)*[)\]])\s?\.|[요까]\?)(?!\s?[”’\"'])"
)
# 표에서 딸려 온 쪽번호와 칸 구분선. 예: "최종확인36| |"
TABLE_TAIL = re.compile(r"\s*\d*\s*\|[\s|\d]*$")
COMPLETE = re.compile(r"(?:[다요음함)\]]\s?\.|[요까]\?)[\"'”’)\]]*$")


@dataclass(frozen=True)
class Context:
    """앞뒤 조각을 이어 붙인 본문. start부터 end까지가 인용한 조각이다."""

    text: str
    start: int
    end: int


def split_id(chunk_id: str) -> tuple[str, int]:
    prefix, number = chunk_id.rsplit("-", 1)
    return prefix, int(number)


def join_parts(before: str, after: str) -> tuple[str, int]:
    """겹치는 부분을 한 번만 남기고 잇는다. (이은 글, after가 시작하는 위치)"""
    for size in range(min(len(before), len(after)), 9, -1):
        if before.endswith(after[:size]):
            return before + after[size:], len(before) - size
    return f"{before}\n{after}", len(before) + 1


def get_context(chunk_id: str) -> Context:
    """인용한 조각의 앞뒤 조각을 색인에서 찾아 잇는다. 쪽이 바뀌면 다음 쪽까지 본다."""
    collection = open_collection()
    prefix, number = split_id(chunk_id)
    source_type = prefix.split("-", 1)[0]
    page = re.fullmatch(r"(.*-)(\d{3})", prefix) if source_type != "case" else None
    neighbors = [f"{prefix}-{number - 1}", f"{prefix}-{number + 1}"]
    where = [prefix]
    if page:
        where += [f"{page[1]}{int(page[2]) + step:03d}" for step in (-1, 1)]
    wanted = [f"{name}-{i}" for name in where for i in range(20)]
    found = collection.get(ids=wanted, include=["documents"])
    texts = dict(zip(found["ids"], found["documents"]))
    heading = ""
    if source_type != "guide":
        # 생활법령과 판례는 조각마다 첫 줄에 같은 제목이 붙어 있다.
        heading = texts[chunk_id].split("\n", 1)[0]

    def find_neighbor(step: int) -> str | None:
        same_page = neighbors[0 if step < 0 else 1]
        found_id = same_page if same_page in texts else None
        if found_id is None and page:
            other = f"{page[1]}{int(page[2]) + step:03d}"
            ids = sorted((i for i in texts if split_id(i)[0] == other), key=split_id)
            found_id = ids[0 if step > 0 else -1] if ids else None
        if found_id is None or not texts[found_id].startswith(heading):
            return None
        return texts[found_id].removeprefix(heading).strip()

    text = texts[chunk_id].removeprefix(heading).strip()
    start, end = 0, len(text)
    if before := find_neighbor(-1):
        text, start = join_parts(before, text)
        end = len(text)
    if after := find_neighbor(1):
        text, _ = join_parts(text, after)
    return Context(text, start, end)


def split_sentences(context: Context, spaced: bool) -> list[str]:
    """인용한 조각에 걸친 문장을 온전한 모습으로 나눈다.

    spaced는 PDF의 줄이 단어 사이에서만 바뀌는 자료(생활법령)면 True다.
    """
    lines = context.text.split("\n")
    sentences: list[tuple[str, int, int]] = []
    current, begin, position, previous = "", 0, 0, ""
    for line in lines:
        # 다음 줄보다 훨씬 짧게 끝난 줄은 소제목이므로 다음 줄과 잇지 않는다.
        is_heading = 0 < len(previous.strip()) < len(line.strip()) * 0.6
        # "1996. 2. / 27. 종전의"처럼 날짜 중간에서 바뀐 줄은 새 항목이 아니다.
        in_date = re.search(r"\d\.\s*$", current) and line.strip()[:1].isdigit()
        is_item = BULLET.match(line.strip()) and not in_date
        if current.strip() and (is_item or (is_heading and not in_date)):
            sentences.append((current, begin, position))
            current = ""
        if not current.strip():
            current, begin = "", position
        current += line + (" " if spaced else "")
        position += len(line) + 1
        while match := SENTENCE_END.search(current):
            rest = current[match.end() :]
            sentences.append((current[: match.end()], begin, position - len(rest)))
            current, begin = rest, position - len(rest)
        previous = line
    if current.strip():
        sentences.append((current, begin, position))
    return [
        TABLE_TAIL.sub("", re.sub(r"\s+", " ", text)).strip()
        for text, first, last in sentences
        if last > context.start and first < context.end and text.strip()
    ]


def pick_sentences(sentences: list[str], answer: str) -> str:
    """답변과 겹치는 단어가 가장 많은, 이어진 문장들."""
    words = set(tokenize(answer))
    best, best_score = "", (-1, -1)
    for first in range(len(sentences)):
        last = first + 1
        while (
            last < len(sentences)
            and len(" ".join(sentences[first : last + 1])) <= EXCERPT_LENGTH
        ):
            last += 1
        picked = sentences[first:last]
        # 끝에 딸려 온 다음 소제목이나 끊긴 문장은 뺀다.
        while len(picked) > 1 and not COMPLETE.search(picked[-1]):
            picked.pop()
        text = " ".join(picked)
        score = len(words & set(tokenize(text[:EXCERPT_LENGTH])))
        if (score, bool(COMPLETE.search(text))) >= best_score:
            best, best_score = text, (score, bool(COMPLETE.search(text)))
    return best


def find_sentences(chunk_id: str, source_type: str, answer: str) -> str | None:
    """근거로 보여 줄 온전한 문장들. 목차나 큰 표처럼 문장으로 나눌 수 없으면 None."""
    context = get_context(chunk_id)
    text = pick_sentences(split_sentences(context, source_type == "easylaw"), answer)
    if not text or (len(text) > 2 * EXCERPT_LENGTH and not COMPLETE.search(text)):
        return None
    return text
