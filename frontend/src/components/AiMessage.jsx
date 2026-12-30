import AnswerText from './AnswerText.jsx'
import Badge from './Badge.jsx'
import Icon from './Icon.jsx'
import SourceCard from './SourceCard.jsx'
import { getErrorMessage } from '../utils/errors.js'

// AI 답변 한 개. status와 grounded에 따라 로딩, 오류, 근거 부족, 근거 있는 답변 중 하나를 그린다.
export default function AiMessage({ message, isChatLoading, onAsk, onOpenSource }) {
  const { status, grounded, time } = message
  const isDone = status === 'done'

  return (
    <div className="ai-message">
      <div className="ai-message-avatar">
        <Icon name="smart_toy" size={22} />
      </div>
      <div className="ai-message-body">
        <div className="ai-message-meta">
          <span className="type-label-md primary">전세안심 AI</span>
          {message.isSample && <Badge tone="warning">예시</Badge>}
          {isDone && grounded && message.sources?.length > 0 && (
            <Badge tone="purple">법령·가이드 근거 답변</Badge>
          )}
          {isDone && grounded && !message.sources?.length && <Badge tone="info">안내</Badge>}
          {isDone && !grounded && <Badge tone="warning">근거 확인 필요</Badge>}
          {time && <span className="type-mono-sm muted">{time}</span>}
        </div>

        {status === 'loading' && (
          <p className="ai-message-status type-body-md">답변을 준비하고 있습니다...</p>
        )}
        {status === 'error' && (
          <p role="alert" className="ai-message-status type-body-md">
            {getErrorMessage(message.errorCode)}
          </p>
        )}
        {isDone && !grounded && <UngroundedAnswer text={message.answer} />}
        {isDone && grounded && !message.sources?.length && (
          <p className="ai-message-status type-body-md">{message.answer}</p>
        )}
        {isDone && grounded && message.sources?.length > 0 && (
          <GroundedAnswer
            message={message}
            isChatLoading={isChatLoading}
            onAsk={onAsk}
            onOpenSource={onOpenSource}
          />
        )}
      </div>
    </div>
  )
}

function UngroundedAnswer({ text }) {
  return (
    <div role="alert" className="ungrounded">
      <Icon name="warning" size={20} className="ungrounded-icon" />
      <div className="ungrounded-text">
        <span className="type-title-md">신뢰할 수 있는 근거 문서가 부족합니다</span>
        <p className="type-body-sm">{text}</p>
      </div>
    </div>
  )
}

function GroundedAnswer({ message, isChatLoading, onAsk, onOpenSource }) {
  // 예시 대화와 Mock 응답에는 nextSteps와 terms가 없다.
  const { answer, sources, nextSteps = [], terms = [], suggestions = [] } = message
  const citedText = [answer, ...nextSteps].join('\n')
  return (
    <>
      <article className="answer-card">
        <div className="answer-card-header">
          <span className="type-label-md accent">AI 법률·안전 분석 요약</span>
          <span className="type-mono-sm muted">근거 문서 {sources.length}건 확인됨</span>
        </div>
        <div className="answer-card-body type-body-md">
          <AnswerText text={answer} />
        </div>
        {nextSteps.length > 0 && (
          <section className="answer-extra">
            <h3 className="type-label-lg primary">이렇게 해 보세요</h3>
            <ol className="next-steps type-body-md">
              {nextSteps.map((step) => (
                <li key={step}>{step}</li>
              ))}
            </ol>
          </section>
        )}
        {terms.length > 0 && (
          <section className="answer-extra">
            <h3 className="type-label-lg primary">어려운 말 풀이</h3>
            <dl className="terms type-body-sm">
              {terms.map(({ term, description }) => (
                <div key={term}>
                  <dt>{term}</dt>
                  <dd>{description}</dd>
                </div>
              ))}
            </dl>
          </section>
        )}
      </article>

      <div className="answer-sources">
        <span className="type-label-md muted">참고 문서 및 근거 문장</span>
        <div className="answer-sources-grid">
          {sources.map((source) => (
            <SourceCard
              key={source.id}
              source={source}
              // 답변이나 할 일에 [1]처럼 인용 번호가 있을 때만 카드에도 번호를 붙인다.
              showNumber={citedText.includes(`[${source.id}]`)}
              onOpen={() => onOpenSource(source)}
            />
          ))}
        </div>
      </div>

      {suggestions.length > 0 && (
        <div className="suggestions">
          <span className="type-label-sm muted">관련 추천 질문</span>
          <div className="suggestions-list">
            {suggestions.map((question) => (
              <button
                key={question}
                type="button"
                className="suggestion type-body-sm"
                disabled={isChatLoading}
                onClick={() => onAsk(question)}
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      )}
    </>
  )
}
