import pytest

from app import config


@pytest.fixture(autouse=True)
def request_log(tmp_path, monkeypatch):
    """테스트의 측정 기록이 실제 results/에 섞이지 않게 임시 폴더에 쓴다."""
    path = tmp_path / "results" / "requests.jsonl"
    monkeypatch.setattr(config, "REQUEST_LOG", path)
    return path
