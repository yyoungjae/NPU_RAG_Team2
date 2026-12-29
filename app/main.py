"""FastAPI 앱."""

from fastapi import FastAPI
from pydantic import BaseModel

from app.rag.retriever import is_index_ready

app = FastAPI(title="전세 계약 전 확인 AI 도우미")


class HealthResponse(BaseModel):
    status: str
    index_ready: bool


@app.get("/health")
def health() -> HealthResponse:
    return HealthResponse(status="ok", index_ready=is_index_ready())
