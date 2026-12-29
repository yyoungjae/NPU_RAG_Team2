"""문서를 추출·분할·임베딩해 Chroma에 저장한다.

실행: uv run python -m scripts.ingest
"""

import re
import sys
from dataclasses import dataclass
from pathlib import Path

import chromadb
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import APIStatusError, OpenAIError
from pypdf import PdfReader

from app import config
from app.rag.clients import create_embeddings

DATA_DIR = config.PROJECT_ROOT / "data"
GUIDE_PDF = DATA_DIR / "전세사기 피해예방 종합안내서(체크리스트 포함).pdf"
GUIDE_TITLE = "전세사기 피해예방 종합안내서"

# PDF 1~2쪽은 인쇄 쪽번호가 없는 체크리스트다. 쪽번호 대신 이름으로 출처를 표시한다.
CHECKLIST_PDF_PAGES = (1, 2)
CHECKLIST_TITLE = f"{GUIDE_TITLE} (앞부분 체크리스트)"

LAW_PDF = DATA_DIR / "주택임대차보호법(법률)(제21065호)(20260102).pdf"
LAW_TITLE = "주택임대차보호법"

# 임시값(글자 수). 작업 3.5에서 검색 결과를 보고 확정한다.
CHUNK_SIZE = 600
CHUNK_OVERLAP = 100

EMBEDDING_BATCH_SIZE = 32


@dataclass(frozen=True)
class Chunk:
    text: str
    metadata: dict[str, str | int]


def extract_pages(pdf_path: Path) -> list[str]:
    """PDF 순서대로 쪽별 텍스트를 반환한다. 0번 항목이 PDF 1쪽이다."""
    return [(page.extract_text() or "").strip() for page in PdfReader(pdf_path).pages]


def find_empty_pages(pages: list[str]) -> list[int]:
    """텍스트가 없는 쪽의 PDF 쪽 순서(1부터)를 반환한다."""
    return [number for number, text in enumerate(pages, start=1) if not text.strip()]


def find_printed_page(text: str) -> int | None:
    """머리글에서 인쇄 쪽번호를 읽는다. 인쇄된 번호가 없으면 None."""
    first_line = text.strip().split("\n", 1)[0].strip()
    # 짝수 쪽은 "22 _  전세사기피해 ...", 홀수 쪽은 "Ⅱ. ... 하기 _ 21" 형식이다.
    match = re.match(r"(\d+)\s*_\s", first_line) or re.search(
        r"\s_\s*(\d+)$", first_line
    )
    return int(match[1]) if match else None


def split_guide(pages: list[str]) -> list[Chunk]:
    """안내서를 쪽 안에서만 분할한다. 쪽번호 없는 표지·간지·발행 정보는 뺀다."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n• ", "\n", " ", ""],
    )
    chunks = []
    for pdf_page, text in enumerate(pages, start=1):
        printed_page = find_printed_page(text)
        if printed_page is not None:
            metadata = {"title": GUIDE_TITLE, "printed_page": printed_page}
            # 쪽마다 반복되는 머리글은 검색에 방해되므로 본문에서 뺀다.
            text = text.strip().partition("\n")[2]
        elif pdf_page in CHECKLIST_PDF_PAGES:
            metadata = {"title": CHECKLIST_TITLE}
        else:
            continue
        metadata |= {"type": "guide", "pdf_page": pdf_page}
        chunks += [Chunk(part, dict(metadata)) for part in splitter.split_text(text)]
    return chunks


def find_effective_date(text: str) -> str:
    """"[시행 2026. 1. 2.]"에서 시행일을 읽어 "2026-01-02"로 반환한다."""
    match = re.search(r"\[시행 (\d{4})\. (\d{1,2})\. (\d{1,2})\.\]", text)
    if match is None:
        raise ValueError("법령에서 시행일을 찾지 못했습니다.")
    year, month, day = map(int, match.groups())
    return f"{year:04d}-{month:02d}-{day:02d}"


def split_articles(pages: list[str]) -> list[tuple[str, str]]:
    """법령 본문을 (조문 번호, 조문 전체 텍스트)로 나눈다. 부칙과 삭제된 조문은 뺀다."""
    text = "\n".join(pages)
    # 쪽마다 반복되는 머리글: "법제처 (쪽번호) 국가법령정보센터"와 법령명
    text = re.sub(
        rf"(?m)^법제처\s+\d+\s+국가법령정보센터\s*\n{LAW_TITLE}[ \t]*\n", "", text
    )
    # 부칙에도 제1조가 있어 본문과 섞이지 않게 잘라 낸다.
    text = re.split(r"(?m)^[ \t]*부칙\s*<", text, maxsplit=1)[0]

    # "제3조의2제2항에 따른"처럼 줄 앞에 온 언급은 제외하고, 제목이나 삭제 표시가 붙은 것만 찾는다.
    headings = list(re.finditer(r"(?m)^[ \t]*(제\d+조(?:의\d+)?)(\(| 삭제)", text))
    ends = [heading.start() for heading in headings[1:]] + [len(text)]
    return [
        (heading[1], text[heading.start() : end].strip())
        for heading, end in zip(headings, ends)
        if heading[2] == "("
    ]


def split_law(pages: list[str]) -> list[Chunk]:
    """법령을 조문 단위로 나누고, 긴 조문은 되도록 항 단위로 나눈다."""
    effective_date = find_effective_date(pages[0])
    chunks = []
    for article, text in split_articles(pages):
        # 나뉜 뒤에도 어느 조문인지 알 수 있게 청크마다 "제3조(대항력 등)"을 붙인다.
        heading = re.match(r"제\d+조(?:의\d+)?\((?:[^()]|\([^()]*\))*\)", text)[0]
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE - len(heading) - 1,
            chunk_overlap=CHUNK_OVERLAP,
            separators=[r"\n(?=[①-⑳])", r"\n", " ", ""],
            is_separator_regex=True,
        )
        metadata = {
            "type": "law",
            "title": LAW_TITLE,
            "article": article,
            "effective_date": effective_date,
        }
        chunks += [
            Chunk(f"{heading}\n{part}", dict(metadata))
            for part in splitter.split_text(text[len(heading) :].strip())
        ]
    return chunks


def make_ids(chunks: list[Chunk]) -> list[str]:
    """위치로 정한 고정 ID. 예: "guide-023-0"(PDF 23쪽), "law-제3조의2-0"."""
    counts: dict[str, int] = {}
    ids = []
    for chunk in chunks:
        meta = chunk.metadata
        if meta["type"] == "guide":
            prefix = f"guide-{meta['pdf_page']:03d}"
        else:
            prefix = f"law-{meta['article']}"
        order = counts.get(prefix, 0)
        counts[prefix] = order + 1
        ids.append(f"{prefix}-{order}")
    return ids


def save_chunks(chunks: list[Chunk], embeddings: Embeddings) -> tuple[int, int]:
    """청크를 저장하고 (저장된 전체 청크 수, 지운 이전 청크 수)를 반환한다."""
    ids = make_ids(chunks)
    texts = [chunk.text for chunk in chunks]
    # 임베딩이 모두 성공한 뒤에 저장한다. 중간에 실패해도 기존 색인은 그대로 남는다.
    vectors = embeddings.embed_documents(texts)

    client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))
    collection = client.get_or_create_collection(
        config.COLLECTION_NAME,
        configuration={"hnsw": {"space": config.DISTANCE_METRIC}},
        embedding_function=None,
    )
    collection.upsert(
        ids=ids,
        embeddings=vectors,
        documents=texts,
        metadatas=[chunk.metadata for chunk in chunks],
    )
    stale = sorted(set(collection.get(include=[])["ids"]) - set(ids))
    if stale:
        collection.delete(ids=stale)
    return collection.count(), len(stale)


def main() -> int:
    missing = [path.name for path in (GUIDE_PDF, LAW_PDF) if not path.is_file()]
    if missing:
        print(f"data 폴더에 파일이 없습니다: {', '.join(missing)}")
        return 1
    pages = extract_pages(GUIDE_PDF)
    print(f"[안내서] 추출한 쪽: {len(pages)}개")
    print(f"[안내서] 비어 있는 쪽(PDF 순서): {find_empty_pages(pages)}")
    printed = [find_printed_page(text) for text in pages]
    unnumbered = [n for n, page in enumerate(printed, start=1) if page is None]
    print(f"[안내서] 인쇄 쪽번호를 찾은 쪽: {len(pages) - len(unnumbered)}개")
    print(f"[안내서] 인쇄 쪽번호가 없는 쪽(PDF 순서): {unnumbered}")
    guide_chunks = split_guide(pages)
    print(f"[안내서] 청크: {len(guide_chunks)}개")
    law_chunks = split_law(extract_pages(LAW_PDF))
    articles = {chunk.metadata["article"] for chunk in law_chunks}
    print(f"[법령] 조문: {len(articles)}개, 청크: {len(law_chunks)}개")

    try:
        embeddings = create_embeddings(config.load_settings())
        embeddings.chunk_size = EMBEDDING_BATCH_SIZE
        total, removed = save_chunks(guide_chunks + law_chunks, embeddings)
    except config.ConfigError as error:
        print(error)
        return 1
    except OpenAIError as error:
        # 오류 본문에 키 일부가 담길 수 있어 종류만 출력한다.
        status = f" HTTP {error.status_code}" if isinstance(error, APIStatusError) else ""
        print(f"임베딩 호출 실패: {type(error).__name__}{status}. 기존 색인은 그대로입니다.")
        return 1
    print(f"[색인] 저장된 청크: {total}개, 지운 이전 청크: {removed}개")
    return 0


if __name__ == "__main__":
    sys.exit(main())
