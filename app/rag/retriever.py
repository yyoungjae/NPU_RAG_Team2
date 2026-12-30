"""Chroma 색인 접근과 검색."""

import math
import re
import threading
from collections import Counter
from dataclasses import dataclass

import chromadb
from chromadb.errors import NotFoundError
from langchain_core.embeddings import Embeddings

from app import config

GUIDE_FILTER = {"type": "guide"}

# (Chroma 필터, 가져올 청크 수). 한데 섞어 검색하면 수가 많은 추가 자료에 기준 법령과
# 안내서가 밀려나므로 자료별로 따로 뽑는다. 정한 이유는 docs/troubleshooting.md에 있다.
SOURCE_GROUPS = (
    ({"title": config.LAW_TITLE}, 4),
    (GUIDE_FILTER, 5),
    ({"$and": [{"type": "law"}, {"title": {"$ne": config.LAW_TITLE}}]}, 3),
)
# 판례와 생활법령 해설. 먼저 검색해 안내서를 찾는 단서로도 쓴다.
REFERENCE_GROUP = ({"type": {"$in": ["case", "easylaw"]}}, 2)

# BM25와 순위 합산(RRF)에서 널리 쓰는 기본값
BM25_K1 = 1.2
BM25_B = 0.75
RRF_K = 60

# 안내서 82~93쪽은 전세사기를 "2-1 임대인 관련 사기"부터 "2-8 기타"까지 나누어 설명한다.
FRAUD_TYPE_PAGES = range(82, 94)
FRAUD_TYPE_HEADING = re.compile(r"(?m)^2-\d ")
FRAUD_TYPE_WORDS = ("종류", "유형", "수법", "사례")

# 여러 요청이 동시에 Chroma를 처음 열면 오류가 나므로 하나씩 연다.
CLIENT_LOCK = threading.Lock()


@dataclass(frozen=True)
class RetrievedChunk:
    id: str
    text: str
    metadata: dict[str, str | int]
    distance: float


class IndexNotReadyError(Exception):
    """색인이 없거나 비어 있어 검색할 수 없을 때 발생한다."""


def open_collection() -> chromadb.Collection:
    """색인을 연다. 없거나 비어 있으면 IndexNotReadyError."""
    # PersistentClient는 폴더가 없으면 새로 만들므로 먼저 확인한다.
    if not (config.CHROMA_DIR / "chroma.sqlite3").is_file():
        raise IndexNotReadyError("색인 폴더가 없습니다.")
    with CLIENT_LOCK:
        client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    try:
        collection = client.get_collection(
            config.COLLECTION_NAME, embedding_function=None
        )
    except NotFoundError as error:
        raise IndexNotReadyError("색인 컬렉션이 없습니다.") from error
    if collection.count() == 0:
        raise IndexNotReadyError("색인이 비어 있습니다.")
    return collection


def is_index_ready() -> bool:
    """색인된 청크가 하나라도 있으면 True."""
    try:
        open_collection()
    except IndexNotReadyError:
        return False
    return True


def format_location(metadata: dict) -> str:
    """"제3조"나 "22쪽"처럼 문서 안의 위치. 둘 다 없으면 빈 문자열."""
    if "article" in metadata:
        return metadata["article"]
    if "printed_page" in metadata:
        return f"{metadata['printed_page']}쪽"
    return ""


def tokenize(text: str) -> list[str]:
    """두 글자씩 겹쳐 자른다. 형태소 분석 없이도 "확정일자를"과 "확정일자"가 맞는다."""
    # "대항력(對抗力)"처럼 괄호에 든 한자는 뺀다.
    text = re.sub(r"\([一-龥\s]+\)", "", text.lower())
    words = re.findall(r"[가-힣]+|[a-z0-9]+", text)
    return [word[i : i + 2] for word in words for i in range(max(1, len(word) - 1))]


def score_keywords(question: str, texts: list[str]) -> list[float]:
    """질문과 겹치는 단어가 많고 드문 단어일수록 높은 BM25 점수."""
    counts = [Counter(tokenize(text)) for text in texts]
    lengths = [count.total() for count in counts]
    average = sum(lengths) / len(lengths) or 1
    scores = [0.0] * len(texts)
    for token in set(tokenize(question)):
        containing = sum(token in count for count in counts)
        weight = math.log(1 + (len(texts) - containing + 0.5) / (containing + 0.5))
        for index, count in enumerate(counts):
            if token in count:
                penalty = 1 - BM25_B + BM25_B * lengths[index] / average
                frequency = count[token]
                scores[index] += (
                    weight * frequency * (BM25_K1 + 1) / (frequency + BM25_K1 * penalty)
                )
    return scores


def rank_by_keywords(text: str, chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    """겹치는 단어가 있는 청크만 키워드 점수순으로 반환한다."""
    if not chunks:
        return []
    scores = score_keywords(text, [chunk.text for chunk in chunks])
    order = sorted(range(len(chunks)), key=lambda i: -scores[i])
    return [chunks[i] for i in order if scores[i] > 0]


def merge_ranks(*rankings: list[RetrievedChunk]) -> list[RetrievedChunk]:
    """여러 순위에서 고르게 앞선 청크가 앞에 오도록 합친다(RRF)."""
    chunks = {chunk.id: chunk for ranking in rankings for chunk in ranking}
    scores = dict.fromkeys(chunks, 0.0)
    for ranking in rankings:
        for rank, chunk in enumerate(ranking, start=1):
            scores[chunk.id] += 1 / (RRF_K + rank)
    return sorted(chunks.values(), key=lambda chunk: -scores[chunk.id])


def rank_chunks(
    question: str, chunks: list[RetrievedChunk], hint: str = ""
) -> list[RetrievedChunk]:
    """의미(벡터) 순위와 키워드 순위를 합친다. hint가 있으면 그 단어로 한 번 더 합친다."""
    by_vector = sorted(chunks, key=lambda chunk: chunk.distance)
    ranked = merge_ranks(by_vector, rank_by_keywords(question, by_vector))
    if hint:
        ranked = merge_ranks(ranked, rank_by_keywords(hint, ranked))
    return ranked


def query_group(
    collection: chromadb.Collection, vector: list[float], where: dict
) -> list[RetrievedChunk]:
    """그룹 전체를 가져온다. 키워드로만 찾을 수 있는 청크도 놓치지 않기 위해서다."""
    found = collection.query(
        query_embeddings=[vector],
        n_results=collection.count(),
        where=where,
        include=["documents", "metadatas", "distances"],
    )
    columns = (found[key][0] for key in ("ids", "documents", "metadatas", "distances"))
    return [RetrievedChunk(*row) for row in zip(*columns)]


def asks_fraud_types(question: str) -> bool:
    """전세사기의 종류를 묻는지. 예방, 신고, 지원을 묻는 질문은 평소처럼 검색한다."""
    other = ("예방", "피하", "막", "대처", "신고", "신청", "지원")
    return (
        "사기" in question
        and any(word in question for word in FRAUD_TYPE_WORDS)
        and not any(word in question for word in other)
    )


def find_fraud_types(chunks: list[RetrievedChunk]) -> list[RetrievedChunk]:
    """전세사기 유형이 하나씩 시작되는 안내서 청크를 쪽 순서로 반환한다."""
    found = [
        chunk
        for chunk in chunks
        if chunk.metadata.get("printed_page") in FRAUD_TYPE_PAGES
        and FRAUD_TYPE_HEADING.search(chunk.text)
    ]
    return sorted(found, key=lambda chunk: (chunk.metadata["printed_page"], chunk.id))


def search(question: str, embeddings: Embeddings) -> list[RetrievedChunk]:
    """자료별로 관련 청크를 뽑아 기준 법령, 안내서, 그 밖의 법령, 해설 순으로 반환한다."""
    # 색인이 없으면 NPU를 호출하기 전에 멈춘다.
    collection = open_collection()
    vector = embeddings.embed_query(question)

    where, limit = REFERENCE_GROUP
    references = rank_chunks(question, query_group(collection, vector, where))[:limit]

    results = []
    for where, limit in SOURCE_GROUPS:
        chunks = query_group(collection, vector, where)
        if where == GUIDE_FILTER and asks_fraud_types(question):
            # 유형이 여러 쪽에 흩어져 있어 몇 개만 뽑으면 답할 때마다 빠지는 유형이 달라진다.
            if fraud_types := find_fraud_types(chunks):
                results += fraud_types
                continue
        # "확정일자"로 물어도 해설에 함께 나오는 "우선변제권"으로 안내서를 찾을 수 있다.
        # 법령은 이렇게 해도 나아지지 않아 질문만으로 찾는다.
        use_hint = references and where == GUIDE_FILTER
        hint = references[0].text if use_hint else ""
        results += rank_chunks(question, chunks, hint)[:limit]
    return results + references
