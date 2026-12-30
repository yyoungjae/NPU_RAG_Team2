"""문서를 추출·분할·임베딩해 Chroma에 저장한다.

실행: uv run python -m scripts.ingest
추출·분할만 확인: uv run python -m scripts.ingest --dry-run
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import chromadb
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import APIStatusError, OpenAIError
from pypdf import PdfReader
from pypdf.errors import PyPdfError

from app import config
from app.rag.clients import create_embeddings

DATA_DIR = config.PROJECT_ROOT / "data"
GUIDE_PDF = DATA_DIR / "전세사기 피해예방 종합안내서(체크리스트 포함).pdf"
GUIDE_TITLE = "전세사기 피해예방 종합안내서"

# PDF 1~2쪽은 인쇄 쪽번호가 없는 체크리스트다. 쪽번호 대신 이름으로 출처를 표시한다.
CHECKLIST_PDF_PAGES = (1, 2)
CHECKLIST_TITLE = f"{GUIDE_TITLE} (앞부분 체크리스트)"

LAW_PDF = DATA_DIR / "주택임대차보호법(법률)(제21065호)(20260102).pdf"
LAW_TITLE = config.LAW_TITLE

# 선택 사항. 이 폴더의 PDF는 내용을 보고 법령·판례·생활법령으로 나눠 함께 색인한다.
EXTRA_DIR = DATA_DIR / "extra"

# 생활법령 PDF가 요구하는 출처 표기
EASYLAW_SOURCE = "법제처 찾기 쉬운 생활법령(http://www.easylaw.go.kr)"

# 국가법령정보센터 PDF의 머리글. "국가법령정보센\n터"처럼 줄이 나뉘기도 한다.
LAW_HEADER = r"법제처\s+(\d+)\s+" + r"\s*".join("국가법령정보센터") + r"[ \t]*\n([^\n]*)(?:\n|$)"
EFFECTIVE_DATE = r"\[시행 (\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\]"
EASYLAW_FOOTER = r"\s*찾기 쉬운 생활법령\s*\n(\d+)\s*/\s*\d+\s*$"
EASYLAW_TOC = r"(?m)^(.*?)[ \t]*(?:\. ){5,}\.?[ \t]*\d+[ \t]*$"

# 글자 수. 정한 이유는 docs/troubleshooting.md에 있다. 바꾸면 색인을 다시 만들어야 한다.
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


def iso_date(year: str, month: str, day: str) -> str:
    return f"{int(year):04d}-{int(month):02d}-{int(day):02d}"


def find_effective_date(text: str) -> str:
    """"[시행 2026. 1. 2.]"에서 시행일을 읽어 "2026-01-02"로 반환한다."""
    match = re.search(EFFECTIVE_DATE, text)
    if match is None:
        raise ValueError("법령에서 시행일을 찾지 못했습니다.")
    return iso_date(*match.groups())


def split_with_heading(
    heading: str, body: str, metadata: dict, separators: list[str]
) -> list[Chunk]:
    """본문을 나누고 조각마다 같은 머리말을 붙인다."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE - len(heading) - 1,
        chunk_overlap=CHUNK_OVERLAP,
        separators=separators,
        is_separator_regex=True,
    )
    return [
        Chunk(f"{heading}\n{part}", dict(metadata))
        for part in splitter.split_text(body.strip())
    ]


def split_articles(pages: list[str], title: str = LAW_TITLE) -> list[tuple[str, str]]:
    """법령 본문을 (조문 번호, 조문 전체 텍스트)로 나눈다. 부칙과 삭제된 조문은 뺀다."""
    text = "\n".join(pages)
    # 쪽마다 반복되는 머리글: "법제처 (쪽번호) 국가법령정보센터"와 법령명
    text = re.sub(
        rf"(?m)^법제처\s+\d+\s+{r'\s*'.join('국가법령정보센터')}\s*\n"
        rf"{re.escape(title)}[ \t]*\n",
        "",
        text,
    )
    # 부칙에도 제1조가 있어 본문과 섞이지 않게 잘라 낸다.
    text = re.split(r"(?m)^[ \t]*부\s?칙\s*<", text, maxsplit=1)[0]
    # 들여 쓴 장·절 제목이 앞 조문의 끝에 붙지 않게 지운다.
    text = re.sub(r"(?m)^[ \t]{2,}제\d+[편장절관](?:의\d+)?[ \t].*$", "", text)

    # "제3조의2제2항에 따른"처럼 줄 앞에 온 언급은 제외하고,
    # 제목이나 삭제·이동 표시가 붙은 것만 찾는다.
    headings = list(
        re.finditer(
            r"(?m)^[ \t]*(제\d+조(?:의\d+)?)(\(| 삭제|\s*(?=\[[^\]\n]*이동))", text
        )
    )
    ends = [heading.start() for heading in headings[1:]] + [len(text)]
    return [
        (heading[1], text[heading.start() : end].strip())
        for heading, end in zip(headings, ends)
        if heading[2] == "("
    ]


def drop_pending_articles(
    articles: list[tuple[str, str]], effective_date: str
) -> tuple[list[tuple[str, str]], list[str]]:
    """아직 시행되지 않은 조문을 빼고 (남은 조문, 뺀 조문 번호)를 반환한다.

    국가법령정보센터 PDF에는 같은 조문의 현행본과 시행 예정본이 함께 실리기도 한다.
    문서의 시행일을 기준으로 삼아 언제 실행해도 결과가 같다.
    """
    kept, dropped = [], []
    current = set()
    for article, text in articles:
        notes = [
            (iso_date(*match.groups()[:3]), match[4].strip())
            for match in re.finditer(
                r"\[시행일:\s*(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\]([^\n]*)", text
            )
        ]
        pending = [scope for date, scope in notes if date > effective_date]
        if pending and (article in current or article in pending):
            dropped.append(article)
            continue
        if article in current:
            raise ValueError(f"{article}가 두 번 나와 현행 조문을 고를 수 없습니다.")
        current.add(article)
        kept.append((article, text))
    return kept, dropped


def split_law(pages: list[str], title: str = LAW_TITLE) -> list[Chunk]:
    """법령을 조문 단위로 나누고, 긴 조문은 되도록 항 단위로 나눈다."""
    effective_date = find_effective_date(pages[0])
    articles, _ = drop_pending_articles(split_articles(pages, title), effective_date)
    chunks = []
    for article, text in articles:
        # 나뉜 뒤에도 어느 조문인지 알 수 있게 청크마다 "제3조(대항력 등)"을 붙인다.
        match = re.match(r"제\d+조(?:의\d+)?\((?:[^()]|\([^()]*\))*\)", text)
        if match is None:
            raise ValueError(f"{title} {article}의 제목을 읽지 못했습니다.")
        heading = match[0]
        # 추가 법령은 조문 번호만으로 구분되지 않으므로 법령명도 붙인다.
        label = heading if title == LAW_TITLE else f"{title} {heading}"
        metadata = {
            "type": "law",
            "title": title,
            "article": article,
            "effective_date": effective_date,
        }
        chunks += split_with_heading(
            label, text[len(heading) :], metadata, [r"\n(?=[①-⑳])", r"\n", " ", ""]
        )
    return chunks


def split_header(page: str) -> tuple[int, str, str] | None:
    """국가법령정보센터 쪽을 (쪽번호, 머리글의 문서명, 본문)으로 나눈다."""
    match = re.match(LAW_HEADER, page)
    if match is None:
        return None
    return int(match[1]), match[2].strip(), page[match.end() :]


def take_law_title(before: str, header: str) -> tuple[str, str]:
    """시행일 바로 앞의 법령명을 읽어 (법령명, 그 앞의 텍스트)를 반환한다."""
    before = re.sub(r"\s*\(\s*약칭:[^)]*\)\s*$", "", before).rstrip()
    lines = before.split("\n")
    # 긴 법령명은 머리글에서 "..."으로 줄어든다.
    prefix = re.sub(r"\s", "", re.sub(r"(\.{2,}|…)$", "", header.strip("「」")))
    for count in range(1, min(3, len(lines)) + 1):
        title = " ".join(line.strip() for line in lines[-count:])
        if prefix and re.sub(r"\s", "", title).startswith(prefix):
            return title, "\n".join(lines[:-count])
    raise ValueError(f"법령명을 읽지 못했습니다: {header}")


def read_laws(pages: list[str]) -> list[tuple[str, list[str]]]:
    """단독 법령이나 법령집 PDF를 (법령명, split_law에 넣을 쪽 목록)으로 나눈다."""
    parsed = [split_header(page) for page in pages]
    if parsed and parsed[0] and not parsed[0][1].startswith("「"):
        _, header, body = parsed[0]
        date = re.search(EFFECTIVE_DATE, body)
        if date is None:
            raise ValueError("법령에서 시행일을 찾지 못했습니다.")
        title, _ = take_law_title(body[: date.start()], header)
        rest = [p[2] if p else t for p, t in zip(parsed[1:], pages[1:])]
        return [(title, [body[date.start() :], *rest])]

    # 법령집: 법령마다 쪽번호가 다시 시작하고 머리글이 「법령명」이다.
    laws: list[tuple[str, list[str]]] = []
    previous = None
    for item in parsed:
        if item is None or not item[1].startswith("「"):
            continue  # 표지, 목차, 제작 정보
        number, header, body = item
        if previous and header == previous[1] and number > previous[0]:
            laws[-1][1].append(body)
        else:
            # 법령명, 시행일, 담당 부서는 첫 쪽의 맨 끝에서 추출된다.
            dates = list(re.finditer(EFFECTIVE_DATE, body))
            if not dates:
                raise ValueError(f"{header}에서 시행일을 찾지 못했습니다.")
            title, rest = take_law_title(body[: dates[-1].start()], header)
            laws.append((title, [f"{dates[-1][0]}\n{rest}"]))
        previous = item
    if not laws:
        raise ValueError("법령을 찾지 못했습니다.")
    return laws


def split_case(pages: list[str]) -> list[Chunk]:
    """판례에서 요지와 이유를 색인한다. 당사자 표시와 재판부 명단은 뺀다."""
    parsed = [split_header(page) for page in pages]
    text = "\n".join(p[2] if p else t for p, t in zip(parsed, pages))
    text = re.sub(r"</?(?:u|b|i|br)\s*/?>", "", text)
    cite = re.search(
        r"(?m)^\[([^\[\]\n]+?)\s+(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})\.\s*([^\[\]\n]+?)\]",
        text,
    )
    if cite is None:
        raise ValueError("판례에서 법원, 선고일, 사건번호를 찾지 못했습니다.")
    court, year, month, day, number = cite.groups()
    name = text[: cite.start()].strip()
    title = f"{court} {year}. {month}. {day}. {number}" + (f" ({name})" if name else "")

    parts = re.split(r"(?m)^[ \t]*【([^】\n]+)】", text[cite.end() :])
    sections = {
        re.sub(r"\s", "", key): body.strip()
        for key, body in zip(parts[1::2], parts[2::2])
    }
    summary = next(
        (key for key in ("판결요지", "결정요지", "판시사항", "결정사항") if sections.get(key)),
        None,
    )
    chosen = {}
    if summary:
        chosen[summary] = sections[summary]
        if sections.get("참조조문"):
            chosen[summary] += f"\n참조조문: {sections['참조조문']}"
    if sections.get("이유"):
        chosen["이유"] = re.sub(
            r"(?m)^\s*(?:대법관|재판관|판사)\s.*\(재판장\)[\s\S]*$", "", sections["이유"]
        )

    chunks = []
    for section, body in chosen.items():
        metadata = {
            "type": "case",
            "title": title,
            "case_number": number,
            "decision_date": iso_date(year, month, day),
            "section": section,
        }
        chunks += split_with_heading(
            f"{title} 【{section}】", body, metadata, [r"\n(?=\[\d+\])", r"\n", " ", ""]
        )
    return chunks


def split_easylaw(pages: list[str]) -> list[Chunk]:
    """생활법령을 쪽과 소제목 안에서 나눈다. 표지, 안내문, 목차는 뺀다."""
    front = "\n".join(pages[:3])
    date = re.search(r"이 정보는 (\d{4})년 (\d{1,2})월 (\d{1,2})일 기준", front)
    topic = re.search(r"(?m)^\[ (.+?) \]\s*$", front)
    if date is None or topic is None:
        raise ValueError("생활법령에서 기준일이나 주제명을 찾지 못했습니다.")
    title = f"{EASYLAW_SOURCE} - {topic[1]}"

    # 목차에 있는 제목만 소제목으로 본다. 본문의 번호 목록과 섞이지 않는다.
    headings = {
        re.sub(r"\s", "", entry)
        for entry in re.findall(EASYLAW_TOC, "\n".join(pages))
        if re.match(r"\d+\.", entry)
    }
    chunks = []
    section = None

    def flush(lines, pdf_page, printed_page):
        body = "\n".join(lines).strip()
        if section is None or not body:
            return
        metadata = {
            "type": "easylaw",
            "title": title,
            "section": section,
            "pdf_page": pdf_page,
            "printed_page": printed_page,
            "as_of_date": iso_date(*date.groups()),
        }
        chunks.extend(split_with_heading(section, body, metadata, [r"\n", " ", ""]))

    for pdf_page, text in enumerate(pages, start=1):
        footer = re.search(EASYLAW_FOOTER, text)
        if footer is None or re.search(EASYLAW_TOC, text):
            continue
        lines = []
        for line in text[: footer.start()].split("\n"):
            if re.sub(r"\s", "", line) in headings:
                flush(lines, pdf_page, int(footer[1]))
                section, lines = line.strip(), []
            else:
                lines.append(line)
        flush(lines, pdf_page, int(footer[1]))
    return chunks


def detect_source(pages: list[str]) -> str | None:
    """추가 자료의 종류를 내용으로 판별한다."""
    first = split_header(pages[0]) if pages else None
    if first and re.search(r"\(판례[^)]*\)", first[1]):
        return "case"
    if any(re.search(EASYLAW_FOOTER, page) for page in pages[:3]):
        return "easylaw"
    if any(split_header(page) for page in pages[:5]):
        return "law"
    return None


def load_law(title: str, pages: list[str]) -> list[Chunk]:
    """추가 법령 하나를 분할하고 결과를 출력한다."""
    chunks = split_law(pages, title)
    if not chunks:
        raise ValueError(f"{title}에서 조문을 찾지 못했습니다.")
    articles = {chunk.metadata["article"] for chunk in chunks}
    date = chunks[0].metadata["effective_date"]
    print(f"[법령] {title} (시행 {date}): 조문 {len(articles)}개, 청크 {len(chunks)}개")
    _, dropped = drop_pending_articles(split_articles(pages, title), date)
    if dropped:
        print(f"[법령] {title}에서 뺀 시행 예정 조문: {', '.join(dropped)}")
    return chunks


def load_extra(seen: set[str]) -> list[Chunk]:
    """data/extra의 PDF를 모두 분할한다. 이미 넣은 문서는 건너뛴다."""
    chunks = []
    for path in sorted(EXTRA_DIR.glob("*.pdf")):
        try:
            pages = extract_pages(path)
            kind = detect_source(pages)
            if kind == "law":
                sources = read_laws(pages)
            elif kind in ("case", "easylaw"):
                found = split_case(pages) if kind == "case" else split_easylaw(pages)
                if not found:
                    raise ValueError("색인할 본문을 찾지 못했습니다.")
                sources = [(found[0].metadata["title"], found)]
            else:
                raise ValueError(
                    "지원하지 않는 형식입니다. 국가법령정보센터의 법령·법령집·판례 PDF와 "
                    "찾기 쉬운 생활법령 PDF만 넣을 수 있습니다."
                )
            for title, source in sources:
                if title in seen:
                    print(f"[제외] {title}: 이미 넣은 문서입니다 ({path.name})")
                    continue
                seen.add(title)
                if kind == "law":
                    chunks += load_law(title, source)
                else:
                    label = "판례" if kind == "case" else "생활법령"
                    print(f"[{label}] {title}: 청크 {len(source)}개")
                    chunks += source
        except (ValueError, PyPdfError) as error:
            raise ValueError(f"{path.name}: {error}") from error
    return chunks


def make_ids(chunks: list[Chunk]) -> list[str]:
    """위치로 정한 고정 ID. 예: "guide-023-0"(PDF 23쪽), "law-제3조의2-0"."""
    counts: dict[str, int] = {}
    ids = []
    for chunk in chunks:
        meta = chunk.metadata
        if meta["type"] == "guide":
            prefix = f"guide-{meta['pdf_page']:03d}"
        elif meta["type"] == "case":
            prefix = f"case-{meta['case_number']}-{meta['section']}"
        elif meta["type"] == "easylaw":
            topic = meta["title"].removeprefix(f"{EASYLAW_SOURCE} - ")
            prefix = f"easylaw-{topic}-{meta['pdf_page']:03d}"
        elif meta["title"] == LAW_TITLE:
            prefix = f"law-{meta['article']}"
        else:
            prefix = f"law-{meta['title']}-{meta['article']}"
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="문서를 추출·분할해 색인한다.")
    parser.add_argument(
        "--dry-run", action="store_true", help="임베딩과 저장 없이 분할 결과만 출력한다."
    )
    args = parser.parse_args(argv)

    has_extra = any(EXTRA_DIR.glob("*.pdf"))
    missing = [
        path.name
        for path in (GUIDE_PDF, LAW_PDF)
        if not path.is_file() and not (path == LAW_PDF and has_extra)
    ]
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

    law_chunks, seen = [], set()
    if LAW_PDF.is_file():
        law_chunks = split_law(extract_pages(LAW_PDF))
        articles = {chunk.metadata["article"] for chunk in law_chunks}
        print(f"[법령] 조문: {len(articles)}개, 청크: {len(law_chunks)}개")
        seen.add(LAW_TITLE)
    try:
        extra_chunks = load_extra(seen)
    except ValueError as error:
        print(f"추가 자료를 읽지 못했습니다. {error}")
        return 1
    # 단독 법령 파일이 없으면 data/extra의 법령집 등에 든 같은 법을 쓴다.
    if LAW_TITLE not in seen:
        print(f"data 폴더에 파일이 없습니다: {LAW_PDF.name}")
        return 1

    chunks = guide_chunks + law_chunks + extra_chunks
    if args.dry_run:
        print(f"[확인] 전체 청크: {len(chunks)}개. 임베딩과 저장은 하지 않았습니다.")
        return 0

    try:
        embeddings = create_embeddings(config.load_settings())
        embeddings.chunk_size = EMBEDDING_BATCH_SIZE
        total, removed = save_chunks(chunks, embeddings)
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
