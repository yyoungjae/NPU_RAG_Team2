"""오류를 PRD 6장의 공통 형식으로 바꾼다. 내부 오류 내용은 응답에 넣지 않는다."""

from dataclasses import dataclass

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.config import ConfigError
from app.rag.articles import ArticleNotFoundError
from app.rag.clients import NpuError, NpuTimeoutError
from app.rag.retriever import IndexNotReadyError


@dataclass(frozen=True)
class ApiError:
    status: int
    code: str
    message: str


INTERNAL_ERROR = ApiError(
    500, "INTERNAL_ERROR", "서버에서 오류가 발생했습니다. 잠시 후 다시 시도해 주세요."
)
# 위에서부터 확인하므로 하위 클래스인 NpuTimeoutError를 NpuError보다 먼저 둔다.
API_ERRORS = (
    (
        RequestValidationError,
        ApiError(422, "INVALID_QUESTION", "질문을 1자 이상 500자 이하로 입력해 주세요."),
    ),
    (
        IndexNotReadyError,
        ApiError(
            503,
            "INDEX_NOT_READY",
            "문서 색인이 없습니다. 색인 스크립트를 먼저 실행해 주세요.",
        ),
    ),
    (
        ArticleNotFoundError,
        ApiError(404, "ARTICLE_NOT_FOUND", "요청한 법령 조문을 찾지 못했습니다."),
    ),
    (
        NpuTimeoutError,
        ApiError(
            504, "NPU_TIMEOUT", "답변 생성이 너무 오래 걸립니다. 잠시 후 다시 시도해 주세요."
        ),
    ),
    (
        NpuError,
        ApiError(
            502, "NPU_ERROR", "NPU 서버와 통신하지 못했습니다. 잠시 후 다시 시도해 주세요."
        ),
    ),
    (
        ConfigError,
        ApiError(502, "NPU_ERROR", "NPU 연결 설정이 없습니다. 서버의 .env를 확인해 주세요."),
    ),
)


def describe_error(error: Exception) -> ApiError:
    for error_type, api_error in API_ERRORS:
        if isinstance(error, error_type):
            return api_error
    return INTERNAL_ERROR


def make_response(error: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=error.status,
        content={"error": {"code": error.code, "message": error.message}},
    )


def handle_error(request: Request, error: Exception) -> JSONResponse:
    return make_response(describe_error(error))


def handle_http_error(request: Request, error: HTTPException) -> JSONResponse:
    """없는 주소나 허용하지 않는 메서드."""
    return make_response(
        ApiError(error.status_code, "HTTP_ERROR", "요청한 주소나 방식을 확인해 주세요.")
    )


def register_error_handlers(app: FastAPI) -> None:
    for error_type, _ in API_ERRORS:
        app.add_exception_handler(error_type, handle_error)
    app.add_exception_handler(HTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_error)
