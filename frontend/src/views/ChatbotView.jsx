import { useEffect, useRef } from 'react'
import AiMessage from '../components/AiMessage.jsx'
import ExampleQuestions from '../components/ExampleQuestions.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import UserMessage from '../components/UserMessage.jsx'
import { EXAMPLE_QUESTIONS } from '../exampleQuestions.js'
import { MAX_QUESTION_LENGTH } from '../hooks/useChat.js'

// 화면 2: AI 챗봇. 대화 상태는 App의 useChat()이 관리하고 여기서는 보여 주기만 한다.
export default function ChatbotView({ hidden, chat, onOpenSource }) {
  const { messages, draft, setDraft, isLoading, sendQuestion } = chat
  const canSubmit = draft.trim() !== '' && !isLoading
  const threadRef = useRef(null)
  const shownMessages = useRef(messages)

  // 질문이나 답변이 추가되면 마지막 메시지가 보이게 스크롤한다. 처음 열 때는 움직이지 않는다.
  useEffect(() => {
    if (shownMessages.current === messages) return
    shownMessages.current = messages
    threadRef.current.lastElementChild.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [messages])

  function handleSubmit(event) {
    event.preventDefault()
    if (!canSubmit) return
    setDraft('')
    sendQuestion(draft)
  }

  return (
    <section hidden={hidden} className="chatbot">
      <PageHeader
        title="전세안심 · 전세계약 AI 챗봇"
        tagIcon="auto_awesome"
        tagText="RAG 법령·가이드 기반"
        description="전세계약 관련 궁금한 점을 입력하면 관련 법률과 전세사기 예방 가이드 출처를 근거로 답변해 드립니다."
      />

      <div className="chatbot-body">
        {messages.length === 0 && (
          <div className="chat-welcome">
            <h2 className="type-headline-md primary">안녕하세요, 전세계약에서 무엇이 궁금하세요?</h2>
            <p className="type-body-md muted">
              직접 질문을 입력하거나, 아래 추천 질문을 눌러 바로 물어보세요.
            </p>
            <ExampleQuestions
              title="추천 질문"
              questions={EXAMPLE_QUESTIONS}
              disabled={isLoading}
              onAsk={sendQuestion}
            />
          </div>
        )}
        <div ref={threadRef} className="chat-thread" aria-live="polite">
          {messages.map((message) =>
            message.role === 'user' ? (
              <UserMessage key={message.id} message={message} />
            ) : (
              <AiMessage
                key={message.id}
                message={message}
                isChatLoading={isLoading}
                onAsk={sendQuestion}
                onOpenSource={onOpenSource}
              />
            ),
          )}
        </div>

        <form className="chat-form" onSubmit={handleSubmit}>
          <input
            type="text"
            aria-label="전세계약 질문 입력"
            placeholder="전세계약, 등기부등본, 특약사항, 보증보험에 대해 무엇이든 물어보세요..."
            className="chat-form-input type-body-md"
            maxLength={MAX_QUESTION_LENGTH}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
          />
          <button type="submit" className="chat-form-button type-label-lg" disabled={!canSubmit}>
            <Icon name="send" size={18} />
            <span>질문 전송</span>
          </button>
        </form>
      </div>
    </section>
  )
}
