import json

import httpx
import pytest
from fastapi.testclient import TestClient
from langchain_core.language_models import FakeListChatModel
from openai import APIConnectionError, APITimeoutError, AuthenticationError

from app import config
from app.config import ConfigError
from app.main import app
from app.rag import pipeline
from app.rag.generator import NO_EVIDENCE
from app.rag.retriever import IndexNotReadyError, RetrievedChunk

SECRET = "secret-test-key"
QUESTION = "홍길동의 대항력은 언제 생기나요?"
REQUEST = httpx.Request("POST", "https://example.test")
LAW = {"type": "law", "title": config.LAW_TITLE, "article": "제3조"}
GUIDE = {"type": "guide", "title": "안내서", "printed_page": 22}
CHUNKS = [
    RetrievedChunk("1", "법령 본문", LAW, 0.1),
    RetrievedChunk("2", "안내서 본문", GUIDE, 0.2),
]


def raise_error(error):
    def fail(*args, **kwargs):
        raise error

    return fail


@pytest.fixture
def use(monkeypatch):
    """검색 결과와 모델 응답을 정한다."""

    def setup(response="답 [1]", chunks=CHUNKS):
        llm = FakeListChatModel(responses=[response])
        monkeypatch.setattr(pipeline, "get_clients", lambda: ("test-model", None, llm, None))
        monkeypatch.setattr(pipeline, "search", lambda question, embeddings: chunks)

    return setup


def post(body):
    return TestClient(app, raise_server_exceptions=False).post("/api/ask", json=body)


def read_log(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_grounded_response(use, request_log):
    use("다음 날부터 생깁니다. [2][1]")
    response = post({"question": f"  {QUESTION} "})
    assert response.status_code == 200
    body = response.json()
    metrics = body.pop("metrics")
    assert body == {
        "answer": "다음 날부터 생깁니다. [1][2]",
        "grounded": True,
        "next_steps": [],
        "terms": [],
        "sources": [
            {
                "id": 1,
                "type": "guide",
                "title": "안내서",
                "article": None,
                "page": 22,
                "excerpt": "안내서 본문",
                "topic": None,
            },
            {
                "id": 2,
                "type": "law",
                "title": config.LAW_TITLE,
                "article": "제3조",
                "page": None,
                "excerpt": "법령 본문",
                "topic": None,
            },
        ],
    }
    assert metrics["model"] == "test-model"
    assert metrics["total_ms"] >= metrics["retrieval_ms"] >= 0
    assert metrics["generation_ms"] >= 0

    [record] = read_log(request_log)
    assert record["success"] is True
    assert (record["error_code"], record["grounded"]) == (None, True)
    assert {key: record[key] for key in metrics} == metrics
    assert record["sources"][1]["article"] == "제3조"
    # 질문 원문과 문서 본문은 남기지 않는다.
    saved = request_log.read_text(encoding="utf-8")
    assert "홍길동" not in saved
    assert "본문" not in saved


def test_ungrounded_response(use):
    use(NO_EVIDENCE)
    body = post({"question": QUESTION}).json()
    assert (body["grounded"], body["sources"]) == (False, [])
    assert "확인 필요" in body["answer"]
    assert body["metrics"]["generation_ms"] is not None


def test_no_chunks_has_no_generation_time(use):
    use(chunks=[])
    body = post({"question": QUESTION}).json()
    assert body["grounded"] is False
    assert body["metrics"]["generation_ms"] is None


@pytest.mark.parametrize(
    "body",
    [
        {"question": ""},
        {"question": "  \n "},
        {"question": "가" * 501},
        {"question": None},
        {"question": 3},
        {},
        [],
    ],
)
def test_invalid_question(use, body):
    use()
    response = post(body)
    assert response.status_code == 422
    assert set(response.json()) == {"error"}
    assert response.json()["error"]["code"] == "INVALID_QUESTION"


def test_500_characters_after_strip_is_valid(use):
    use()
    assert post({"question": " " + "가" * 500 + " "}).status_code == 200


ERRORS = [
    (IndexNotReadyError("C:/비밀/경로"), 503, "INDEX_NOT_READY"),
    (APITimeoutError(REQUEST), 504, "NPU_TIMEOUT"),
    (APIConnectionError(message=SECRET, request=REQUEST), 502, "NPU_ERROR"),
    (
        AuthenticationError(SECRET, response=httpx.Response(401, request=REQUEST), body=None),
        502,
        "NPU_ERROR",
    ),
    (RuntimeError(SECRET), 500, "INTERNAL_ERROR"),
]


@pytest.mark.parametrize(("error", "status", "code"), ERRORS)
def test_search_errors(use, monkeypatch, request_log, error, status, code):
    use()
    monkeypatch.setattr(pipeline, "search", raise_error(error))
    response = post({"question": QUESTION})
    assert response.status_code == status
    assert set(response.json()["error"]) == {"code", "message"}
    assert response.json()["error"]["code"] == code
    assert SECRET not in response.text
    assert "비밀" not in response.text

    [record] = read_log(request_log)
    assert (record["success"], record["error_code"]) == (False, code)
    assert record["generation_ms"] is None
    assert SECRET not in json.dumps(record)


def test_generation_timeout_is_recorded(use, monkeypatch, request_log):
    use()

    class TimeoutLLM(FakeListChatModel):
        def _call(self, *args, **kwargs):
            raise APITimeoutError(REQUEST)

    llm = TimeoutLLM(responses=[""])
    monkeypatch.setattr(pipeline, "get_clients", lambda: ("test-model", None, llm, None))
    response = post({"question": QUESTION})
    assert (response.status_code, response.json()["error"]["code"]) == (504, "NPU_TIMEOUT")
    [record] = read_log(request_log)
    assert (record["success"], record["error_code"]) == (False, "NPU_TIMEOUT")
    assert record["generation_ms"] is not None


def test_missing_settings(monkeypatch):
    monkeypatch.setattr(pipeline, "get_clients", raise_error(ConfigError("RNGD_API_KEY")))
    response = post({"question": QUESTION})
    assert (response.status_code, response.json()["error"]["code"]) == (502, "NPU_ERROR")
    assert "RNGD_API_KEY" not in response.text


def test_unwritable_log_does_not_block_answer(use, tmp_path, monkeypatch):
    use()
    blocker = tmp_path / "file"
    blocker.write_text("")
    monkeypatch.setattr(config, "REQUEST_LOG", blocker / "requests.jsonl")
    assert post({"question": QUESTION}).status_code == 200


def test_unknown_address_uses_common_format():
    response = TestClient(app).get("/api/nothing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "HTTP_ERROR"


@pytest.mark.parametrize(
    ("question", "is_clarified"),
    [
        ("이사하는 날 뭘 해야 하나요?", True),
        ("입주할 때 확인할 것은?", True),
        ("계약이 끝나고 이사 나갈 때 뭘 해야 하나요?", False),
        ("보증금을 못 받았는데 이사해도 되나요?", False),
        ("대항력은 언제 생기나요?", False),
    ],
)
def test_moving_in_is_clarified(question, is_clarified):
    clarified = pipeline.clarify_question(question)
    assert clarified.startswith(question)
    assert (clarified != question) == is_clarified
