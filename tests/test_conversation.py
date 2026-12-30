from app.rag.conversation import search_text, small_talk_reply
from app.rag.pipeline import ask


def test_slang_greeting_does_not_search(monkeypatch):
    monkeypatch.setattr("app.rag.pipeline.search", lambda *args: (_ for _ in ()).throw(AssertionError))
    response = ask("ㅎㅇ")
    assert response.grounded is True
    assert response.sources == []
    assert response.answer.startswith("안녕하세요")
    assert response.metrics.generation_ms is None


def test_other_chat_uses_model_without_search(monkeypatch):
    from langchain_core.language_models import FakeListChatModel

    monkeypatch.setattr("app.rag.pipeline.search", lambda *args: (_ for _ in ()).throw(AssertionError))
    monkeypatch.setattr(
        "app.rag.pipeline.get_clients",
        lambda: ("test-model", None, FakeListChatModel(responses=["심심하시면 전세 질문도 해 보세요."]), None),
    )
    response = ask("오늘 뭐 먹지")
    assert response.sources == []
    assert "심심하시면" in response.answer
    assert response.metrics.generation_ms is not None


def test_long_unrelated_question_still_searches():
    assert small_talk_reply("가" * 500) is None


def test_greeting_and_lease_question():
    assert "같이 정리" in small_talk_reply("심심해")
    assert "안녕하세요" in small_talk_reply("ㅎㅇ")
    assert "안녕하세요" in small_talk_reply("안녕")
    assert small_talk_reply("전입신고하면 언제부터 보호받나요?") is None


def test_search_text_adds_everyday_terms():
    text = search_text("집주인이 보증금을 안 돌려주면 어떻게 하나요?")
    assert "임차권등기명령" in text
    assert search_text("대항력은 언제 생기나요?") == "대항력은 언제 생기나요?"
