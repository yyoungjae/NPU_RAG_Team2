"""인사·잡담과 쉬운 말 질문을 검색 전에 정리한다.

확실한 인사와 잡담만 일상 대화로 보낸다. 애매하면 자료를 검색해, 전세 질문에 근거 없이
답하는 일을 막는다.
"""

import re

# 이 말이 있으면 자료에서 답을 찾는다. 인사로 짧게 끝내지 않는다.
LEASE_WORDS = (
    "전세", "월세", "보증금", "집주인", "임대", "임차", "계약", "등기", "전입",
    "확정", "대항", "중개", "이사", "집", "방", "원룸", "아파트", "경매",
    "근저당", "신탁", "주민등록", "차임", "입주", "특약", "대리인", "압류", "갱신", "변제",
    "배당", "빌라", "오피스텔", "다가구", "다세대", "주택", "세입자", "세대", "건물", "부동산",
    "보증", "반환", "소송", "법률", "법령", "보호법", "조문", "보험", "대출", "수리", "누수",
    "하자", "해지", "내용증명", "깡통", "사기",
)

# (질문에 들어 있으면, 검색에 덧붙일 말). 사회초년생이 쓰는 말을 자료의 용어와 연결한다.
SEARCH_HINTS = (
    (("안 돌려", "안돌려", "못 받", "못받", "안 줘", "안줘"), "보증금 반환 임차권등기명령"),
    (("팔리", "새 집주인", "집주인이 바"), "임대인 지위 승계 대항력"),
    (("올려", "올릴", "인상"), "차임 또는 보증금 증액"),
    (("전입", "이사", "보호"), "대항력 주택의 인도 전입신고"),
    (("등기", "계약 전", "위험한", "확인"), "등기사항증명서 표제부 갑구 을구"),
    (("확정일자",), "우선변제권"),
    (("중개",), "공인중개사 확인 설명 의무"),
)

GREETING = (
    "안녕하세요. 전세 계약을 준비할 때 무엇을 확인하면 되는지 쉬운 말로 알려 드려요. "
    "예를 들어 \"전입신고하면 언제부터 보호받나요?\"처럼 물어보세요."
)
THANKS = "천만에요. 계약 전에 더 궁금한 점이 있으면 편하게 물어보세요."
HELP = (
    "전세 계약 전에 확인할 것과, 보증금을 지키는 절차를 안내서와 법령에서 찾아 알려 드려요. "
    "어려운 법률 용어를 몰라도 평소 말로 질문하시면 됩니다."
)
UNCLEAR = (
    "무슨 뜻인지 잘 모르겠어요. 전세 계약에 대해 궁금한 점을 편하게 물어봐 주세요. "
    "예를 들어 \"집주인이 보증금을 안 돌려주면 어떻게 하나요?\"처럼요."
)


def _matches(text: str, words: tuple[str, ...]) -> bool:
    return any(word in text for word in words)


def is_lease_question(question: str) -> bool:
    return any(word in question for word in LEASE_WORDS)


CHAT_PROMPT = """\
당신은 전세 계약을 처음 준비하는 사람과 편하게 대화하는 도우미입니다.
인사, 감사, 잡담에는 짧고 따뜻한 존댓말로 받아 줍니다.
날씨, 장소, 음식, 뉴스, 시세, 사람 이름처럼 확인할 수 없는 내용은 지어내지 않습니다. 그런 질문에는 모른다고 말하고 전세 질문을 안내합니다.
법률 설명, 조문, 금액, 절차는 말하지 않습니다.
답은 두 문장 안으로 끝냅니다."""

# 줄임말과 채팅 표현. 긴 것부터 비교한다.
GREETINGS = ("ㅎㅇㅎㅇ", "ㅎㅇ요", "헬로우", "헬로", "하잉", "하이", "안뇽", "안냥", "안녕", "방가", "반가", "hello", "hi", "ㅎㅇ")
GOODBYES = ("굿나잇", "잘자요", "잘자", "잘가요", "잘가", "빠이", "바이", "ㅂㅂ", "ㅂㅇ")
THANKS_WORDS = ("ㄳㄳ", "ㄱㅅㄱㅅ", "땡큐", "감사", "고마", "ㄱㅅ", "ㄳ")
LAUGHS = ("ㅋㅋㅋ", "ㅎㅎㅎ", "ㅋㅋ", "ㅎㅎ", "ㅋ", "ㅎ")


# 인사말 뒤에 붙는 말. 인사말과 이것을 빼고 남는 말이 없으면 인사만 한 것이다.
ENDINGS = re.compile(
    r"하세요|하십니까|하세용|하이|합니다|해요|드려요|드립니다|워요|웠어요|워|습니다|"
    r"정말|진짜|너무|많이|[요용네넵ㅎㅋㅠㅜ^]"
)
QUESTION = re.compile(
    r"\?|뭐|뭘|무엇|무슨|어떻|어떤|어디|언제|얼마|누구|왜|나요|까요|가요|는지|은지|알려|설명|궁금"
)
IDLE = re.compile(r"(?:너|넌|너는|지금|오늘)*(?:뭐해|뭐함|뭐하니|뭐하세요|뭐하고있어)요?")
HELP_QUESTION = re.compile(
    r"(?:너|넌|너는|네가|여기|여기서|이거|이건|이걸로|이앱|이서비스|챗봇|은|는)*"
    r"(?:(?:뭐|뭘|무엇|어떤걸|어떤거)[를을가]?(?:할수|해줄수|도와줄수|물어볼수|되|돼).{0,6}"
    r"|기능이?뭐.{0,4}|어떻게(?:써|사용).{0,5})"
)
# 전세 질문에는 나오지 않는 일상 대화 말
CHAT_WORDS = (
    "날씨", "먹지", "먹을까", "먹었", "맛집", "메뉴추천", "배고", "졸려", "잘지냈", "잘지내",
    "이름이뭐", "이름뭐", "너누구", "넌누구", "누구야", "누구세요", "사람이야", "로봇이", "농담",
    "노래", "영화", "사랑해", "귀여", "똑똑하", "재밌", "재미있",
)
SHORT_REPLIES = (
    "네", "넵", "예", "응", "어", "아", "오", "와", "아니", "아니요", "아하", "오호", "오케이", "ok",
    "알겠어", "알겠어요", "알겠습니다", "그렇구나", "그렇군요", "좋아", "좋아요", "대박", "헐",
)


def compact(question: str) -> str:
    return re.sub(r"[\s~!?.,]+", "", question.lower())


def _is_only(question: str, words: tuple[str, ...], at_start: bool = False) -> bool:
    """words로 인사만 하고 다른 것은 묻지 않았으면 True."""
    text = compact(question)
    if not (text.startswith(words) if at_start else any(word in text for word in words)):
        return False
    rest = text
    for word in words:
        rest = rest.replace(word, "")
    if not ENDINGS.sub("", rest):
        return True
    # "안녕 우선변제권이 뭐예요?"처럼 묻는 말이 남아 있으면 자료를 검색한다.
    return not QUESTION.search(question)


def fixed_reply(question: str) -> str | None:
    """자주 쓰는 인사와 잡담은 정해 둔 말로 바로 답한다. 전세 질문이면 None."""
    text = compact(question)
    # "방가"의 "방"은 집에 있는 방이 아니다.
    if is_lease_question(text.replace("방가", "")) or len(text) > 40:
        return None
    if _is_only(question, GREETINGS, at_start=True):
        return GREETING
    if _is_only(question, GOODBYES):
        return "다음에 또 물어보세요. 계약 전에 궁금한 점이 생기면 편하게 말씀해 주세요."
    if _is_only(question, THANKS_WORDS):
        return THANKS
    if text and not text.strip("ㅋㅎ"):
        return "ㅎㅎ 더 궁금한 점이 있으면 편하게 물어보세요."
    if "심심" in text:
        return "그럴 때는 전세 계약 전에 무엇을 보면 되는지 같이 정리해 볼까요?"
    if IDLE.fullmatch(text):
        return "전세 계약 질문을 기다리고 있어요. 궁금한 점을 편하게 물어보세요."
    if text in ("사용법", "도움말") or "사용법알려" in text or HELP_QUESTION.fullmatch(text):
        return HELP
    return None


def is_chat(question: str) -> bool:
    """정해 둔 인사는 아니지만, 자료를 찾을 필요가 없는 것이 확실한 짧은 일상 대화.

    잡담인지 애매하면 False를 반환해 자료를 검색하게 한다.
    """
    text = compact(question)
    if fixed_reply(question) is not None or is_lease_question(text) or len(text) > 40:
        return False
    # "ㅇㅇ", "ㅠㅠ", "!!"처럼 낱글자나 기호뿐인 말
    is_noise = not re.search(r"[가-힣a-z0-9]", text)
    return is_noise or text in SHORT_REPLIES or _matches(text, CHAT_WORDS)


def small_talk_reply(question: str) -> str | None:
    """기존 호출과 테스트를 위해 정해 둔 답만 반환한다."""
    return fixed_reply(question)


def search_text(question: str) -> str:
    """쉬운 말에 자료에서 쓰는 용어를 덧붙여 검색용 질문을 만든다."""
    # 조문을 묻는 질문에 덧붙이면 정작 근거 조문(Q4의 제3조의2)을 인용하지 않는다.
    if "조문" in question:
        return question
    hints = [hint for words, hint in SEARCH_HINTS if any(word in question for word in words)]
    return question if not hints else f"{question}\n{' '.join(hints)}"
