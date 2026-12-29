from app.config import EMBEDDING_MODEL, Settings
from app.rag.clients import EMBEDDING_TIMEOUT_SECONDS, create_embeddings

SETTINGS = Settings("https://example.test/v1", "secret-test-key", "test-model")


def test_embedding_settings():
    embeddings = create_embeddings(SETTINGS)
    assert embeddings.check_embedding_ctx_length is False
    assert embeddings.model == EMBEDDING_MODEL
    assert embeddings.openai_api_base == SETTINGS.base_url
    assert embeddings.request_timeout == EMBEDDING_TIMEOUT_SECONDS
    assert SETTINGS.api_key not in repr(embeddings)
