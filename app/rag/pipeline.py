"""질문 하나를 검색부터 답변까지 처리하고 시간을 기록한다."""

import time
from dataclasses import asdict
from functools import lru_cache

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from app.config import load_settings
from app.errors import describe_error
from app.metrics import record_request
from app.rag.clients import (
    convert_npu_errors,
    create_llm,
    create_query_embeddings,
    create_steps_llm,
)
from app.rag.conversation import CHAT_PROMPT, fixed_reply, is_chat, search_text
from app.rag.generator import Answer, answer_question
from app.rag.retriever import search
from app.schemas import AskResponse, Metrics, SourceItem, TermItem


@lru_cache(maxsize=1)
def get_clients() -> tuple[str, Embeddings, BaseChatModel, BaseChatModel]:
    """(모델 ID, 임베딩, 답변용 LLM, 할 일용 LLM). 요청마다 새로 연결하지 않도록 한 번만 만든다."""
    settings = load_settings()
    return (
        settings.model,
        create_query_embeddings(settings),
        create_llm(settings),
        create_steps_llm(settings),
    )


def clarify_question(question: str) -> str:
    """"이사하는 날"은 들어가는 이사로 밝혀 준다. 밝히지 않으면 나가는 이사로 답한다."""
    is_moving = any(word in question for word in ("이사", "입주"))
    is_leaving = any(
        word in question
        for word in ("나가", "나갈", "나와", "퇴거", "끝", "종료", "만료", "반환", "돌려", "못 받")
    )
    if is_moving and not is_leaving:
        return f"{question} (새 전셋집에 입주하는 이사. 잔금 지급, 전입신고, 확정일자)"
    return question


def elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


def ask(question: str, question_id: str | None = None) -> AskResponse:
    """답변을 반환한다. 성공과 실패를 모두 기록하고, 오류는 그대로 다시 낸다.

    question_id는 테스트 질문의 번호(Q1~Q5)이다. 일반 질문은 비워 둔다.
    """
    model = retrieval_ms = generation_ms = None
    started = time.perf_counter()
    question = clarify_question(question)
    try:
        model, embeddings, llm, steps_llm = get_clients()
        reply = fixed_reply(question)
        if is_chat(question):
            retrieval_ms = 0
            generation_started = time.perf_counter()
            try:
                with convert_npu_errors():
                    response = llm.invoke([("system", CHAT_PROMPT), ("human", question)])
                reply = response.text.strip() or (
                    "편하게 말씀해 주세요. 전세 계약에서 궁금한 점이 있으면 그걸 물어보셔도 됩니다."
                )
            finally:
                generation_ms = elapsed_ms(generation_started)
            answer = Answer(reply, grounded=True, sources=[])
        elif reply is None:
            retrieval_started = time.perf_counter()
            try:
                with convert_npu_errors():
                    chunks = search(search_text(question), embeddings)
            finally:
                retrieval_ms = elapsed_ms(retrieval_started)

            generation_started = time.perf_counter()
            try:
                answer = answer_question(question, chunks, llm, steps_llm)
            finally:
                # 검색 결과가 없으면 생성 모델을 호출하지 않는다.
                generation_ms = elapsed_ms(generation_started) if chunks else None
        else:
            # 인사와 잡담은 자료를 찾지 않고 정해 둔 말로 답한다.
            retrieval_ms = 0
            answer = Answer(reply, grounded=True, sources=[])
    except Exception as error:
        record_request(
            question_id=question_id,
            model=model,
            retrieval_ms=retrieval_ms,
            generation_ms=generation_ms,
            total_ms=elapsed_ms(started),
            success=False,
            error_code=describe_error(error).code,
        )
        raise

    metrics = Metrics(
        model=model,
        retrieval_ms=retrieval_ms,
        generation_ms=generation_ms,
        total_ms=elapsed_ms(started),
    )
    sources = [SourceItem(**asdict(source)) for source in answer.sources]
    record_request(
        question_id=question_id,
        **metrics.model_dump(),
        success=True,
        grounded=answer.grounded,
        sources=[source.model_dump(exclude={"excerpt"}) for source in sources],
    )
    return AskResponse(
        answer=answer.text,
        grounded=answer.grounded,
        sources=sources,
        next_steps=answer.next_steps,
        terms=[TermItem(**asdict(term)) for term in answer.terms],
        metrics=metrics,
    )
