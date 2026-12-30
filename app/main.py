"""FastAPI 앱."""

from fastapi import FastAPI

from app.errors import register_error_handlers
from app.rag.retriever import is_index_ready
from app.routers import articles, ask
from app.schemas import HealthResponse

app = FastAPI(title="전세 계약 전 확인 AI 도우미")
app.include_router(ask.router)
app.include_router(articles.router)
register_error_handlers(app)


@app.get("/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok", index_ready=is_index_ready())
