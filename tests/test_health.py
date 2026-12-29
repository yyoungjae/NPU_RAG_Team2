import chromadb
import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app


@pytest.fixture
def chroma_dir(tmp_path, monkeypatch):
    path = tmp_path / "chroma_db"
    monkeypatch.setattr(config, "CHROMA_DIR", path)
    return path


def get_health():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    return response.json()


def test_no_index_folder(chroma_dir):
    assert get_health() == {"status": "ok", "index_ready": False}
    assert not chroma_dir.exists()


def test_missing_then_empty_then_filled_collection(chroma_dir):
    client = chromadb.PersistentClient(path=str(chroma_dir))
    assert get_health()["index_ready"] is False
    collection = client.create_collection(
        config.COLLECTION_NAME, embedding_function=None
    )
    assert get_health()["index_ready"] is False
    collection.add(ids=["1"], embeddings=[[0.1, 0.2]], documents=["본문"])
    assert get_health()["index_ready"] is True
