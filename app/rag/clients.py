"""NPU 서버의 모델을 호출하는 클라이언트."""

from langchain_openai import OpenAIEmbeddings

from app.config import EMBEDDING_MODEL, Settings

EMBEDDING_TIMEOUT_SECONDS = 60


def create_embeddings(settings: Settings) -> OpenAIEmbeddings:
    """색인과 검색이 함께 쓰는 임베딩 클라이언트."""
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        base_url=settings.base_url,
        api_key=settings.api_key,
        timeout=EMBEDDING_TIMEOUT_SECONDS,
        # 기본값(True)은 문장을 OpenAI 토큰 번호로 바꿔 보낸다. 이 모델은 토큰 체계가
        # 달라 오류 없이 틀린 벡터가 나오므로 원문 그대로 보낸다.
        check_embedding_ctx_length=False,
    )
