"""질의 API."""

from fastapi import APIRouter

from app.rag import pipeline
from app.schemas import AskRequest, AskResponse, ErrorResponse

router = APIRouter(prefix="/api")


@router.post(
    "/ask",
    responses={status: {"model": ErrorResponse} for status in (422, 502, 503, 504)},
)
def ask(request: AskRequest) -> AskResponse:
    # NPU 호출이 동기 방식이라 async가 아닌 def로 선언한다.
    return pipeline.ask(request.question)
