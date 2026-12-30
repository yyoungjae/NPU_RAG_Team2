"""NPU 서버의 모델을 호출하는 클라이언트."""

from collections.abc import Iterator
from contextlib import contextmanager

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from openai import APIStatusError, APITimeoutError, OpenAIError

from app.config import EMBEDDING_MODEL, Settings

EMBEDDING_TIMEOUT_SECONDS = 60
# 질문 하나의 임베딩은 보통 0.1초 안에 끝난다.
QUERY_EMBEDDING_TIMEOUT_SECONDS = 10
# 생성은 보통 5초 안팎이지만 동시에 6개를 보내면 24초까지 걸렸다(2026-12-30 실측).
GENERATION_TIMEOUT_SECONDS = 60
# 할 일은 없어도 답변은 보여 줄 수 있으므로 오래 기다리지 않는다.
STEPS_TIMEOUT_SECONDS = 20
# 사고 과정에 쓰는 토큰도 포함한다.
MAX_ANSWER_TOKENS = 4096


class NpuError(Exception):
    """NPU API 호출 실패. 인증 실패와 연결 실패를 포함한다."""


class NpuTimeoutError(NpuError):
    """NPU API가 제한 시간 안에 응답하지 않았다."""


@contextmanager
def convert_npu_errors() -> Iterator[None]:
    """NPU 호출 오류를 NpuError나 NpuTimeoutError로 바꾼다."""
    # 원래 오류에는 응답 본문과 키 일부가 담길 수 있어 종류와 상태 코드만 남긴다.
    try:
        yield
    except APITimeoutError:
        raise NpuTimeoutError("NPU API 시간 초과") from None
    except APIStatusError as error:
        message = f"NPU API 오류: HTTP {error.status_code}"
        if error.status_code in (408, 504):
            raise NpuTimeoutError(message) from None
        raise NpuError(message) from None
    except OpenAIError as error:
        raise NpuError(f"NPU API 오류: {type(error).__name__}") from None


def create_embeddings(
    settings: Settings, timeout: float = EMBEDDING_TIMEOUT_SECONDS, max_retries: int = 2
) -> OpenAIEmbeddings:
    """색인과 검색이 함께 쓰는 임베딩 클라이언트."""
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        base_url=settings.base_url,
        api_key=settings.api_key,
        timeout=timeout,
        max_retries=max_retries,
        # 기본값(True)은 문장을 OpenAI 토큰 번호로 바꿔 보낸다. 이 모델은 토큰 체계가
        # 달라 오류 없이 틀린 벡터가 나오므로 원문 그대로 보낸다.
        check_embedding_ctx_length=False,
    )


def create_query_embeddings(settings: Settings) -> OpenAIEmbeddings:
    """질문용 임베딩 클라이언트. 사용자가 기다리므로 짧게 기다리고 다시 시도하지 않는다."""
    return create_embeddings(settings, QUERY_EMBEDDING_TIMEOUT_SECONDS, max_retries=0)


def create_llm(
    settings: Settings,
    timeout: float | None = None,
    enable_thinking: bool = True,
) -> ChatOpenAI:
    """답변 생성 클라이언트. 호출은 convert_npu_errors() 안에서 한다."""
    return ChatOpenAI(
        model=settings.model,
        base_url=settings.base_url,
        api_key=settings.api_key,
        timeout=timeout or GENERATION_TIMEOUT_SECONDS,
        # 다시 시도하면 사용자가 시간 제한의 몇 배를 기다리게 된다.
        max_retries=0,
        # 같은 질문에는 되도록 같은 답을 하게 한다.
        temperature=0,
        max_tokens=MAX_ANSWER_TOKENS,
        # 끄면 3초쯤 빠르지만 권리와 조문을 자주 틀린다. 비교 결과는
        # docs/troubleshooting.md에 있다. 사고 과정은 답변과 따로 오므로 섞이지 않는다.
        extra_body={"chat_template_kwargs": {"enable_thinking": enable_thinking}},
    )


def create_steps_llm(settings: Settings) -> ChatOpenAI:
    """할 일 생성 클라이언트. 답변을 보고 고르기만 하므로 사고 과정을 꺼서 빠르게 한다."""
    return create_llm(settings, STEPS_TIMEOUT_SECONDS, enable_thinking=False)
