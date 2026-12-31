import { USE_MOCK } from '../api.js'
import { isEnabled } from '../features.js'

const NOTICES = {
  workspace: '이 화면의 대화, 문서, 매물 정보는 예시이며 실제 분석 결과가 아닙니다.',
  chatbot: '"예시" 표시가 있는 대화는 실제 AI 답변이 아닙니다.',
  map: '지도와 매물 정보는 예시이며 실제 시세나 안전 등급이 아닙니다.',
  risk: '이 리포트는 예시이며 실제 등기부등본을 분석한 결과가 아닙니다.',
  compare: '매물 정보와 안전점수는 예시이며 실제 분석 결과가 아닙니다.',
}

// 워크스페이스에는 다른 기능의 예시 카드와 문서가 함께 나온다.
const HAS_EXAMPLES = {
  workspace: ['documentUpload', 'map', 'risk', 'compare'].some(isEnabled),
  chatbot: isEnabled('sampleConversation'),
  checklist: false, // 안내서의 실제 내용
}

// 실제 데이터가 아닌 내용을 알리는 줄. 화면이 실제 API와 연결되면 해당 문구를 지운다.
export default function DemoNotice({ currentView }) {
  const hasExamples = HAS_EXAMPLES[currentView] ?? true
  if (!hasExamples && !USE_MOCK) return null

  return (
    <p className="demo-notice type-label-sm">
      <strong>개발 중:</strong> {hasExamples && NOTICES[currentView]}
      {USE_MOCK && ' Mock 모드이므로 새 질문에도 고정된 예시 응답이 나옵니다.'}
    </p>
  )
}
