from types import SimpleNamespace as NS
from unittest.mock import MagicMock

import openai
import pytest

from app.config import EMBEDDING_MODEL, Settings
from scripts import check_npu

MODEL = "test-model"
KEY = "secret-test-key"


@pytest.fixture
def client(monkeypatch):
    fake = MagicMock()
    fake.models.list.return_value = [NS(id=MODEL), NS(id=EMBEDDING_MODEL)]
    fake.chat.completions.create.return_value = NS(
        choices=[NS(message=NS(content="서울입니다."))]
    )
    fake.embeddings.create.return_value = NS(data=[NS(embedding=[0.1] * 8)])
    monkeypatch.setattr(check_npu, "OpenAI", lambda **kwargs: fake)
    monkeypatch.setattr(
        check_npu, "load_settings", lambda: Settings("https://example.test", KEY, MODEL)
    )
    return fake


def test_success(client, capsys):
    assert check_npu.main() == 0
    output = capsys.readouterr().out
    assert "서울입니다." in output
    assert "[임베딩 차원] 8" in output


def test_missing_model_stops_before_calls(client, capsys):
    client.models.list.return_value = [NS(id=MODEL)]
    assert check_npu.main() == 1
    assert f"{EMBEDDING_MODEL}: 없음" in capsys.readouterr().out
    client.chat.completions.create.assert_not_called()
    client.embeddings.create.assert_not_called()


def test_auth_error_does_not_print_key(client, capsys):
    client.models.list.side_effect = openai.AuthenticationError(
        f"bad key {KEY}", response=MagicMock(status_code=401), body=None
    )
    assert check_npu.main() == 1
    output = capsys.readouterr().out
    assert "HTTP 401" in output
    assert KEY not in output
