"""법령 조문 전체를 보여 주는 API."""

from dataclasses import asdict

from fastapi import APIRouter

from app.rag.articles import get_article
from app.schemas import ArticleResponse, ErrorResponse

router = APIRouter(prefix="/api")


@router.get(
    "/articles",
    responses={status: {"model": ErrorResponse} for status in (404, 422, 503)},
)
def article(title: str, article: str) -> ArticleResponse:
    return ArticleResponse(**asdict(get_article(title, article)))
