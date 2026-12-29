"""모델 목록을 조회하고 생성과 임베딩을 한 번씩 호출한다.

실행: uv run python -m scripts.check_npu
"""

import sys

from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI

from app.config import EMBEDDING_MODEL, ConfigError, load_settings

TIMEOUT_SECONDS = 60


def check(client: OpenAI, model: str) -> bool:
    available = {item.id for item in client.models.list()}
    missing = []
    for label, model_id in (("생성", model), ("임베딩", EMBEDDING_MODEL)):
        found = model_id in available
        print(f"[{label} 모델] {model_id}: {'있음' if found else '없음'}")
        if not found:
            missing.append(model_id)
    if missing:
        print("사용 가능한 모델:", ", ".join(sorted(available)) or "없음")
        print("필요한 모델이 없어 멈춥니다. 팀에서 모델을 다시 정해 주세요.")
        return False

    completion = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "대한민국의 수도는 어디인가요?"}],
        max_tokens=1024,
    )
    answer = (completion.choices[0].message.content or "").strip()
    print(f"[생성 응답] {answer or '(비어 있음)'}")

    embedding = client.embeddings.create(model=EMBEDDING_MODEL, input=["전세 계약"])
    dimension = len(embedding.data[0].embedding)
    print(f"[임베딩 차원] {dimension}")
    return bool(answer) and dimension > 0


def main() -> int:
    try:
        settings = load_settings()
    except ConfigError as error:
        print(error)
        return 1

    client = OpenAI(
        base_url=settings.base_url,
        api_key=settings.api_key,
        timeout=TIMEOUT_SECONDS,
        max_retries=0,
    )
    # 서버 오류 본문에 키 일부가 담길 수 있어 본문은 출력하지 않는다.
    try:
        return 0 if check(client, settings.model) else 1
    except APITimeoutError:
        print(f"시간 초과: {TIMEOUT_SECONDS}초 안에 응답이 없습니다.")
    except APIConnectionError:
        print("연결 실패: 네트워크와 RNGD_BASE_URL을 확인해 주세요.")
    except APIStatusError as error:
        print(f"API 오류: HTTP {error.status_code}")
        if error.status_code in (401, 403):
            print("API 키가 잘못됐거나 만료됐을 수 있습니다.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
