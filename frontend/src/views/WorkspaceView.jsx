import { useState } from 'react'
import AnswerText from '../components/AnswerText.jsx'
import Badge from '../components/Badge.jsx'
import DocumentPanel from '../components/DocumentPanel.jsx'
import ExampleQuestions from '../components/ExampleQuestions.jsx'
import FeatureCard from '../components/FeatureCard.jsx'
import Icon from '../components/Icon.jsx'
import { EXAMPLE_QUESTIONS } from '../exampleQuestions.js'
import { isEnabled } from '../features.js'
import { fetchWorkspaceSummary } from '../featureApi.js'
import { MAX_QUESTION_LENGTH } from '../hooks/useChat.js'
import { useFeatureData } from '../hooks/useFeatureData.js'
import { getLocation } from '../utils/source.js'

// 화면 1: 워크스페이스(첫 화면)
export default function WorkspaceView({ hidden, isLoading, onAsk, onNavigate, onOpenSource }) {
  const summary = useFeatureData(fetchWorkspaceSummary)
  const hasDocuments = isEnabled('documentUpload')

  return (
    <section hidden={hidden} className="workspace">
      <div className="workspace-header">
        <div className="workspace-title">
          <button
            type="button"
            aria-label="AI 챗봇으로 이동"
            className="back-button"
            onClick={() => onNavigate('chatbot')}
          >
            <Icon name="arrow_back" size={20} />
          </button>
          <h1 className="type-headline-lg">AI 전세계약 안전 워크스페이스</h1>
        </div>
        {hasDocuments && (
          <div className="rag-status">
            <span className="rag-status-dot" />
            <span className="type-label-md">내 문서 검색 준비 중</span>
            <span className="rag-status-switch">
              <span />
            </span>
          </div>
        )}
      </div>

      <section className={`hero ${hasDocuments ? 'has-documents' : ''}`}>
        <div className="hero-chat">
          <div className="hero-intro">
            <p className="type-title-lg primary">
              전세계약 전에 궁금한 점을 물어보면, 안내서와 법령에서 근거를 찾아 답해 드립니다.
            </p>
            <ExampleQuestions
              title="추천 질문을 누르면 챗봇이 바로 답변합니다"
              questions={EXAMPLE_QUESTIONS}
              disabled={isLoading}
              onAsk={onAsk}
            />
          </div>
          {hasDocuments && summary && (
            <SampleConversation
              conversation={summary.conversation}
              onOpenSource={onOpenSource}
            />
          )}
          <QuickQuestionForm isLoading={isLoading} onAsk={onAsk} />
        </div>
        {hasDocuments && <DocumentPanel />}
      </section>

      {summary && <FeatureCards summary={summary} onNavigate={onNavigate} />}
    </section>
  )
}

// 업로드 문서를 근거로 답하는 예시. 해당 기능의 백엔드가 없어 고정된 Mock 대화만 보여 준다.
function SampleConversation({ conversation, onOpenSource }) {
  return (
    <div className="hero-conversation">
      <div className="hero-question">
        <div className="hero-question-meta">
          <Badge tone="warning">예시</Badge>
          <span className="type-mono-sm muted">{conversation.time}</span>
          <span className="type-label-sm primary">내 질문</span>
        </div>
        <div className="hero-question-bubble">
          <p className="type-body-sm">{conversation.question}</p>
        </div>
      </div>

      <div className="hero-answer">
        <div className="hero-answer-avatar">
          <Icon name="smart_toy" size={18} />
        </div>
        <div className="hero-answer-body">
          <div className="hero-answer-meta">
            <Badge tone="warning">예시</Badge>
            <span className="type-label-sm primary">전세안심 AI</span>
            <span className="type-label-sm accent">내 문서 + 법령 근거</span>
          </div>
          <article className="hero-answer-card type-body-sm">
            <AnswerText text={conversation.answer} />
          </article>
          <div className="hero-sources">
            {conversation.sources.map((source) => (
              <article key={source.id} className="hero-source">
                <div className="hero-source-header">
                  <span className="hero-source-title type-label-md">{source.title}</span>
                  <span className="page-tag page-tag-compact type-mono-sm">
                    {getLocation(source)}
                  </span>
                </div>
                <p className="type-body-sm muted">"{source.excerpt}"</p>
                <div className="hero-source-footer">
                  <button
                    type="button"
                    className="text-button type-label-sm"
                    onClick={() => onOpenSource(source)}
                  >
                    <Icon name="article" size={14} />
                    <span>근거 자세히 보기</span>
                  </button>
                </div>
              </article>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

function QuickQuestionForm({ isLoading, onAsk }) {
  const [question, setQuestion] = useState('')
  const canSubmit = question.trim() !== '' && !isLoading

  function handleSubmit(event) {
    event.preventDefault() // 폼 전송에 따른 페이지 새로고침을 막는다.
    if (!canSubmit) return
    onAsk(question)
    setQuestion('')
  }

  return (
    <form className="quick-form" onSubmit={handleSubmit}>
      <input
        type="text"
        aria-label="질문 입력"
        placeholder="전세계약 법령에 대해 질문하세요..."
        className="quick-form-input type-body-sm"
        maxLength={MAX_QUESTION_LENGTH}
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
      />
      <button type="submit" className="quick-form-button type-label-md" disabled={!canSubmit}>
        질문 전송
      </button>
    </form>
  )
}

const MAP_PROVIDERS = ['카카오맵', '구글맵']

function FeatureCards({ summary, onNavigate }) {
  const [mapProvider, setMapProvider] = useState(MAP_PROVIDERS[0])
  const { market, risk, saved } = summary

  return (
    <section className="feature-cards">
      {isEnabled('map') && (
        <FeatureCard
          title="지도 · 시세 비교"
          aside={
            <div className="provider-toggle">
              {MAP_PROVIDERS.map((provider) => (
                <button
                  key={provider}
                  type="button"
                  aria-pressed={provider === mapProvider}
                  className={`type-label-sm ${provider === mapProvider ? 'is-active' : ''}`}
                  onClick={() => setMapProvider(provider)}
                >
                  {provider}
                </button>
              ))}
            </div>
          }
          buttonText="부동산 지도 열기"
          onOpen={() => onNavigate('map')}
        >
          {mapProvider} {market.area} 기준 전세 평균 <strong>{market.jeonseAverage}</strong>(전세가율{' '}
          {market.jeonseRatio}), 월세 <strong>{market.monthlyRent}</strong> 시세를 비교합니다.
        </FeatureCard>
      )}

      {isEnabled('risk') && (
        <FeatureCard
          title="계약 위험도 분석"
          aside={
            <span className="badge badge-sm tone-warning type-label-sm">
              주의 {risk.warningCount}건
            </span>
          }
          buttonText="위험도 리포트 보기"
          onOpen={() => onNavigate('risk')}
        >
          {risk.propertyName} 등기부등본 권리관계·근저당·HUG 가입 요건을 항목별로 진단합니다.
        </FeatureCard>
      )}

      {isEnabled('compare') && (
        <FeatureCard
          title="매물 비교 · 관리"
          aside={
            <span className="badge badge-sm tone-purple type-mono-sm">저장 {saved.length}곳</span>
          }
          buttonText="매물 비교함 열기"
          onOpen={() => onNavigate('compare')}
        >
          {saved.map(({ name, score }) => `${name}(${score}점)`).join(', ')}의 전세가율과 특약을 나란히
          비교합니다.
        </FeatureCard>
      )}
    </section>
  )
}
