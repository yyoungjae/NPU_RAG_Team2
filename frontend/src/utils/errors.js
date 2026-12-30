// 오류 코드(PRD 6장)별 안내 문구. SERVER_DOWN은 서버에 연결하지 못했을 때 api.js가 붙인다.
// NO_EXPLANATION은 문서 설명의 근거를 확인하지 못했을 때 api.js가 붙인다.
const ERROR_MESSAGES = {
  INVALID_QUESTION: '질문을 1자 이상 500자 이하로 입력해 주세요.',
  INDEX_NOT_READY: '검색할 문서가 준비되지 않았습니다. 관리자에게 문서 색인을 요청해 주세요.',
  NPU_ERROR: 'AI 서버와 통신하지 못했습니다. 잠시 후 다시 시도해 주세요.',
  NPU_TIMEOUT: '답변이 늦어져 요청을 멈췄습니다. 잠시 후 다시 시도해 주세요.',
  NO_EXPLANATION: '이 문서의 쉬운 설명을 만들지 못했습니다. 위의 원문을 확인해 주세요.',
  SERVER_DOWN: '서버에 연결할 수 없습니다. 서버가 켜져 있는지 확인해 주세요.',
}
const DEFAULT_MESSAGE = '요청을 처리하지 못했습니다. 잠시 후 다시 시도해 주세요.'

export function getErrorMessage(code) {
  return ERROR_MESSAGES[code] ?? DEFAULT_MESSAGE
}
