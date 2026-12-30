"""API 요청과 응답 모델. 형식은 PRD 6장을 따른다."""

from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class AskRequest(BaseModel):
    question: Question


class SourceItem(BaseModel):
    id: int
    type: Literal["guide", "law", "case", "easylaw"]
    title: str
    article: str | None
    page: int | None
    excerpt: str
    # 생활법령의 주제 번호(예: "2.3.1"). 공식 사이트의 해당 주제로 연결할 때 쓴다.
    topic: str | None = None


class TermItem(BaseModel):
    term: str
    description: str


class Metrics(BaseModel):
    model: str
    retrieval_ms: int
    # 생성 모델을 호출하지 않으면 None
    generation_ms: int | None
    total_ms: int


class AskResponse(BaseModel):
    answer: str
    grounded: bool
    sources: list[SourceItem]
    # 할 일 순서와 쉬운 용어 풀이. 근거가 없는 답변에는 비어 있다.
    next_steps: list[str]
    terms: list[TermItem]
    metrics: Metrics


class ArticleResponse(BaseModel):
    title: str
    article: str
    effective_date: str
    text: str


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class HealthResponse(BaseModel):
    status: str
    index_ready: bool
