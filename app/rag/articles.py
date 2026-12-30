"""색인의 조각을 이어 붙여 법령 조문 전체를 되살린다.

안내서와 생활법령은 원문을 재배포하지 않도록 여기서 다루지 않는다.
"""

import re
from dataclasses import dataclass

from app.rag.retriever import open_collection, tokenize

# "제3조의2(보증금의 회수)". 괄호 안에 「민법」 같은 말과 괄호가 또 들어가기도 한다.
HEADING = re.compile(r"제\d+조(?:의\d+)?\((?:[^()]|\([^()]*\))*\)")
# 새 줄에서 시작해야 하는 항, 호, 개정 표시. 연도("2013. 8. 13.")는 호가 아니다.
ITEM_START = re.compile(r"[①-⑳]|\d{1,2}(?:의\d+)?\.\s|\[")
SUBITEM_START = re.compile(r"([가-하])\.\s")
SUBITEMS = "가나다라마바사아자차카타파하"


SCORE_LENGTH = 200


class ArticleNotFoundError(Exception):
    """색인에 없는 법령이나 조문을 요청했다."""


@dataclass(frozen=True)
class Article:
    title: str
    article: str
    effective_date: str
    text: str


def merge_parts(parts: list[str]) -> str:
    """앞 조각의 끝과 뒤 조각의 처음이 겹치면 한 번만 남기고 잇는다."""
    merged = parts[0]
    for part in parts[1:]:
        size = next(
            (n for n in range(min(len(merged), len(part)), 0, -1) if merged.endswith(part[:n])),
            0,
        )
        merged += part[size:] if size else f"\n{part}"
    return merged


class WordList:
    """법령 본문에 온전히 나온 단어. 줄이 단어 중간에서 바뀌었는지 짐작하는 데 쓴다."""

    def __init__(self, texts: list[str]):
        self.words: set[str] = set()
        for text in texts:
            for line in text.split("\n"):
                # 줄의 처음과 끝 단어는 잘린 것일 수 있다.
                self.words.update(line.split()[1:-1])
        self.starts = {word[:2] for word in self.words if len(word) > 1}
        self.ends = {word[-2:] for word in self.words if len(word) > 1}

    def is_split(self, before: str, after: str) -> bool:
        """before와 after가 원래 한 단어였으면 True."""
        if before + after in self.words:
            return True
        if before.endswith(","):
            return False
        can_end = before in self.words or (len(before) > 1 and before[-2:] in self.ends)
        can_start = after in self.words or (len(after) > 1 and after[:2] in self.starts)
        return not (can_end and can_start)


def join_lines(text: str, words: WordList) -> str:
    """PDF의 줄바꿈을 없애고 항, 호, 목마다 줄을 바꾼다."""
    result = ""
    next_subitem = 0
    for line in text.split("\n"):
        line = re.sub(r"\s+", " ", line).strip()
        if not line:
            continue
        # "<개정 2013. 8. 13.>"의 날짜가 줄 앞에 와도 호로 보지 않는다.
        in_revision = result.rfind("<") > result.rfind(">")
        subitem = SUBITEM_START.match(line)
        if not result or (ITEM_START.match(line) and not in_revision):
            result += f"\n{line}"
            next_subitem = 0
        elif subitem and SUBITEMS.find(subitem[1]) == next_subitem:
            # "하여야 한 / 다. 이 경우"처럼 잘린 말과 구분하려고 가, 나, 다 순서를 확인한다.
            result += f"\n{line}"
            next_subitem += 1
        elif words.is_split(result.split()[-1], line.split()[0]):
            result += line
        else:
            result += f" {line}"
    return result.strip()


def get_article(title: str, article: str) -> Article:
    collection = open_collection()
    found = collection.get(where={"type": "law"}, include=["documents", "metadatas"])
    parts = []
    for chunk_id, text, meta in zip(found["ids"], found["documents"], found["metadatas"]):
        if (meta["title"], meta["article"]) == (title, article):
            # ID는 "law-제3조의2-0"처럼 조각 순서로 끝난다.
            parts.append((int(chunk_id.rsplit("-", 1)[1]), text, meta["effective_date"]))
    if not parts:
        raise ArticleNotFoundError(f"{title} {article}")
    parts.sort()
    # 조각마다 붙인 조문 제목은 맨 앞에 한 번만 쓴다.
    heading = HEADING.search(parts[0][1])
    bodies = [text[HEADING.search(text).end() :].strip("\n") for _, text, _ in parts]
    body = join_lines(merge_parts(bodies), WordList(found["documents"]))
    return Article(title, article, parts[0][2], f"{heading[0]}\n{body}")


def split_paragraphs(text: str) -> list[str]:
    """조문을 항(①, ②)마다 나눈다. 항이 없으면 조문 전체가 하나다."""
    body = text.removeprefix(HEADING.match(text)[0]).strip()
    # 맨 끝의 "[전문개정 2008. 3. 21.]"은 근거가 아니므로 뺀다.
    body = re.sub(r"(?:\n\[[^\n]*\])+$", "", body)
    return [part.strip() for part in re.split(r"\n(?=[①-⑳])", body) if part.strip()]


def find_paragraph(article: Article, chunk_text: str, answer: str) -> str | None:
    """인용한 조각에 든 항 가운데 답변과 가장 관련 있는 항 전체. 못 찾으면 None."""
    chunk = re.sub(r"\s", "", chunk_text)
    words = set(tokenize(answer))
    best, best_score = None, -1
    for paragraph in split_paragraphs(article.text):
        # 긴 항은 조각에 일부만 들어 있을 수 있다.
        compact = re.sub(r"\s", "", paragraph)
        size = 30
        pieces = [compact[i : i + size] for i in range(0, max(1, len(compact) - size), size)]
        included = [piece for piece in pieces if piece in chunk]
        if not included:
            continue
        # 긴 항이 단어가 많다는 이유만으로 뽑히지 않게 앞부분만 비교한다.
        score = len(words & set(tokenize(paragraph[:SCORE_LENGTH])))
        if score > best_score:
            best, best_score = paragraph, score
    return best
