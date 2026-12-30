// 백엔드(FastAPI) 호출. 화면은 askQuestion()만 사용한다. API 키는 여기에 넣지 않는다.

// `npm run dev:mock`으로 실행했을 때만 true. `dev`와 `build`는 실제 API를 호출한다.
export const USE_MOCK = import.meta.env.MODE === 'mock'

// 질문을 보내고 PRD 6장 형식의 응답 { answer, grounded, sources, metrics }를 돌려준다.
export async function askQuestion(question) {
  if (USE_MOCK) {
    const { mockAskQuestion } = await import('./mockApi.js')
    return mockAskQuestion(question)
  }
  return requestAnswer(question)
}

// 실제 통신: POST /api/ask
async function requestAnswer(question) {
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  // fetch는 4xx, 5xx 응답에서 예외를 던지지 않으므로 직접 확인한다.
  if (!response.ok) {
    throw new Error(`질문 요청 실패: HTTP ${response.status}`)
  }
  return response.json()
}
