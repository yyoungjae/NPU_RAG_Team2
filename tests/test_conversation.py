import pytest

from app.rag.conversation import fixed_reply, is_chat, search_text, small_talk_reply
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


@pytest.mark.parametrize(
    "question",
    [
        "우선변제권이 뭐예요?", "묵시적 갱신이 뭐예요?", "특약에 뭘 넣어야 해요?", "특약에 뭐가 들어가면 되나요?",
        "대리인이 나오면 뭐해야 해요?", "깡통주택이 뭐예요?", "압류가 있으면 위험한가요?", "강아지 키워도 되나요?",
        "하이마트 옆 빌라 괜찮아요?", "하이마트 근처는 괜찮아요?", "안녕하세요 우선변제권이 뭐예요?",
        "안녕하세요, 갑구가 뭐예요?", "감사합니다. 그럼 을구는 뭐예요?", "명의자 이름이 다르면 어떻게 해요?",
        "보일러가 고장 났어요", "내용증명 어떻게 써요?", "수선 의무는 누구에게 있나요?", "수탁자가 누구예요?",
        "최우선변제금은 얼마예요?", "갑자기 나가라고 해요", "돈을 못 받아서 힘들어요",
    ],
)
def test_possible_lease_question_is_always_searched(question):
    assert fixed_reply(question) is None
    assert is_chat(question) is False


@pytest.mark.parametrize(
    "question",
    [
        "안녕하세요", "안녕하세요?", "안녕하십니까", "ㅎㅇ요", "하이", "hi", "방가방가", "안녕 반가워요", "감사합니다",
        "정말 고마워요!", "감사합니다 이해했어요", "ㄱㅅ", "잘가요", "ㅋㅋㅋㅋㅋ", "심심해", "뭐해?", "너 뭐 할 수 있어?",
        "사용법 알려줘", "여기서 뭘 물어볼 수 있어?",
    ],
)
def test_clear_greetings_get_fixed_reply(question):
    assert fixed_reply(question) is not None


@pytest.mark.parametrize(
    "question", ["오늘 뭐 먹지", "오늘 날씨 어때?", "너 이름이 뭐야?", "ㅇㅇ", "네", "알겠습니다", "농담 해줘"]
)
def test_clear_chat_is_not_searched(question):
    assert is_chat(question) is True


def test_search_text_keeps_question_about_articles():
    question = "확정일자를 받으면 어떤 권리가 생기고, 근거 조문은 무엇인가요?"
    assert search_text(question) == question
    assert "우선변제권" in search_text("확정일자는 꼭 받아야 하나요?")
