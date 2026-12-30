import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app.config import EMBEDDING_MODEL, Settings
from app.rag import clients
from app.rag.clients import (
    EMBEDDING_TIMEOUT_SECONDS,
    QUERY_EMBEDDING_TIMEOUT_SECONDS,
    GENERATION_TIMEOUT_SECONDS,
    NpuError,
    NpuTimeoutError,
    convert_npu_errors,
    create_embeddings,
    create_llm,
    create_query_embeddings,
)

SETTINGS = Settings("https://example.test/v1", "secret-test-key", "test-model")


def test_embedding_settings():
    embeddings = create_embeddings(SETTINGS)
    assert embeddings.check_embedding_ctx_length is False
    assert embeddings.model == EMBEDDING_MODEL
    assert embeddings.openai_api_base == SETTINGS.base_url
    assert embeddings.request_timeout == EMBEDDING_TIMEOUT_SECONDS
    assert SETTINGS.api_key not in repr(embeddings)


def test_query_embeddings_fail_fast():
    embeddings = create_query_embeddings(SETTINGS)
    assert embeddings.model == EMBEDDING_MODEL
    assert embeddings.check_embedding_ctx_length is False
    assert embeddings.request_timeout == QUERY_EMBEDDING_TIMEOUT_SECONDS
    assert embeddings.max_retries == 0


def test_llm_settings():
    llm = create_llm(SETTINGS)
    assert llm.model_name == SETTINGS.model
    assert llm.request_timeout == GENERATION_TIMEOUT_SECONDS
    assert llm.max_retries == 0
    assert llm.extra_body == {"chat_template_kwargs": {"enable_thinking": True}}
    assert SETTINGS.api_key not in repr(llm)


@pytest.fixture
def fake_npu():
    """정한 상태 코드나 지연으로 응답하는 로컬 서버. 받은 요청 수도 센다."""

    class Handler(BaseHTTPRequestHandler):
        status = 500
        delay = 0
        requests = 0

        def do_POST(self):
            type(self).requests += 1
            # 본문을 읽지 않고 닫으면 Windows에서 응답 전에 연결이 끊기기도 한다.
            self.rfile.read(int(self.headers["Content-Length"]))
            time.sleep(self.delay)
            body = f'{{"error": {{"message": "{SETTINGS.api_key}"}}}}'.encode()
            try:
                self.send_response(self.status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except ConnectionError:
                pass  # 시간 초과로 클라이언트가 먼저 끊은 경우

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    Handler.url = f"http://127.0.0.1:{server.server_port}/v1"
    yield Handler
    server.shutdown()
    server.server_close()


def call_llm(url):
    settings = Settings(url, SETTINGS.api_key, SETTINGS.model)
    with convert_npu_errors():
        create_llm(settings).invoke("질문")


@pytest.mark.parametrize(
    ("status", "expected"),
    [(401, NpuError), (500, NpuError), (504, NpuTimeoutError)],
)
def test_status_errors_hide_response_body(fake_npu, status, expected):
    fake_npu.status = status
    with pytest.raises(NpuError) as caught:
        call_llm(fake_npu.url)
    assert type(caught.value) is expected
    assert str(status) in str(caught.value)
    assert SETTINGS.api_key not in "".join(traceback.format_exception(caught.value))
    assert fake_npu.requests == 1


def test_slow_response_is_timeout(fake_npu, monkeypatch):
    monkeypatch.setattr(clients, "GENERATION_TIMEOUT_SECONDS", 0.2)
    fake_npu.delay = 0.6
    with pytest.raises(NpuTimeoutError):
        call_llm(fake_npu.url)
    assert fake_npu.requests == 1


def test_connection_failure_is_not_timeout():
    closed = ThreadingHTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler)
    port = closed.server_port
    closed.server_close()
    with pytest.raises(NpuError) as caught:
        call_llm(f"http://127.0.0.1:{port}/v1")
    assert type(caught.value) is NpuError


def test_steps_llm_is_faster_and_waits_less():
    answer, steps = create_llm(SETTINGS), clients.create_steps_llm(SETTINGS)
    assert steps.request_timeout < answer.request_timeout
    thinking = [
        llm.extra_body["chat_template_kwargs"]["enable_thinking"] for llm in (answer, steps)
    ]
    assert thinking == [True, False]
