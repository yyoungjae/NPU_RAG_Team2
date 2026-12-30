from app.rag.glossary import GLOSSARY, MAX_TERMS, find_terms


def names(text):
    return [term.term for term in find_terms(text)]


def test_terms_follow_text_order_and_use_main_name():
    assert names("등기부등본의 갑구를 보고 확정일자를 받으세요.") == [
        "등기사항증명서",
        "갑구",
        "확정일자",
    ]


def test_longer_term_hides_shorter_one():
    assert names("최우선변제권과 가압류") == ["최우선변제권", "가압류"]
    assert names("최우선변제권과 우선변제권") == ["최우선변제권", "우선변제권"]


def test_limits_terms_and_ignores_plain_text():
    text = " ".join(words[0] for words, _ in GLOSSARY)
    assert len(find_terms(text)) == MAX_TERMS
    assert find_terms("안녕하세요") == []


def test_every_term_has_its_own_description():
    words = [word for group, _ in GLOSSARY for word in group]
    assert len(words) == len(set(words))
    assert all(description for _, description in GLOSSARY)
