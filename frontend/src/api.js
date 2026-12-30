// 백엔드(FastAPI) 호출. 화면은 askQuestion()만 사용한다. API 키는 여기에 넣지 않는다.

// `npm run dev:mock`으로 실행했을 때만 true. `dev`와 `build`는 실제 API를 호출한다.
export const USE_MOCK = import.meta.env.MODE === 'mock'

// 화면에서 오류를 구분하는 데 쓴다. code는 PRD 6장의 오류 코드이거나 SERVER_DOWN이다.
export class ApiError extends Error {
  constructor(code) {
    super(code)
    this.name = 'ApiError'
    this.code = code
  }
}

// 질문을 보내고 PRD 6장 형식의 응답 { answer, grounded, sources, next_steps, terms, metrics }를 돌려준다.
export async function askQuestion(question) {
  if (USE_MOCK) {
    const { mockAskQuestion } = await import('./mockApi.js')
    return mockAskQuestion(question)
  }
  return requestAnswer(question)
}

// 근거 하나의 쉬운 설명을 AI에게 묻는다. 전용 API가 없어 질문 API(/api/ask)를 그대로 쓴다.
// 답변이 그 문서를 근거로 하지 않았으면 다른 문서의 설명일 수 있으므로 NO_EXPLANATION 오류로 바꾼다.
export async function askSourceExplanation({ title, article, page, excerpt }) {
  // "전세 계약"이 없으면 백엔드가 일상 대화로 볼 수 있고, 발췌문이 있어야 그 문서를 잘 찾는다.
  const name = [title, article, page && `${page}쪽`].filter(Boolean).join(' ')
  const question = `전세 계약을 하는 세입자에게 ${name}의 내용을 쉬운 말로 설명해 주세요. 원문의 일부: ${excerpt}`
  const { answer, grounded, sources } = await askQuestion(question.slice(0, 500))
  const isCited = sources.some(
    (source) => source.title === title && source.article === article && source.page === page,
  )
  if (!grounded || !isCited) throw new ApiError('NO_EXPLANATION')
  return answer.replace(/\s*\[\d+\]/g, '') // 근거 카드가 없는 창이므로 [1] 같은 인용 번호를 뺀다.
}

// 실제 통신: POST /api/ask
function requestAnswer(question) {
  return requestJson('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
}

// 법령 조문 전체 { title, article, effective_date, text }를 가져온다.
export function fetchArticle(title, article) {
  return requestJson(`/api/articles?${new URLSearchParams({ title, article })}`)
}

async function requestJson(url, options) {
  let response
  try {
    response = await fetch(url, options)
  } catch {
    throw new ApiError('SERVER_DOWN')
  }
  const body = await response.json().catch(() => null)
  // fetch는 4xx, 5xx 응답에서 예외를 던지지 않으므로 직접 확인한다.
  // FastAPI가 꺼져 있으면 개발 서버의 프록시가 JSON이 아닌 오류를 돌려준다.
  if (!response.ok) {
    throw new ApiError(body?.error?.code ?? 'SERVER_DOWN')
  }
  if (body === null) throw new ApiError('INTERNAL_ERROR')
  return body
}
