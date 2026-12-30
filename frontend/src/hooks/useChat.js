import { useRef, useState } from 'react'
import { askQuestion } from '../api.js'
import { findFollowUpQuestions } from '../followUpQuestions.js'

export const MAX_QUESTION_LENGTH = 500 // PRD 6장: 공백 제거 후 1~500자

// 질문 전송과 대화 목록을 관리한다. 답변은 api.js의 askQuestion()으로만 받는다.
export function useChat(initialMessages) {
  const [messages, setMessages] = useState(initialMessages)
  const [draft, setDraft] = useState('') // 챗봇 입력창의 내용
  const [isLoading, setIsLoading] = useState(false)
  // 화면이 다시 그려지기 전에 연달아 들어온 전송까지 막는다.
  const isSending = useRef(false)

  async function sendQuestion(text) {
    const question = text.trim()
    if (question === '' || isSending.current) return

    isSending.current = true
    setIsLoading(true)
    const userMessage = { id: crypto.randomUUID(), role: 'user', time: '방금 전', text: question }
    const aiMessage = { id: crypto.randomUUID(), role: 'ai', status: 'loading' }
    setMessages((current) => [...current, userMessage, aiMessage])

    // 로딩 중이던 AI 메시지를 결과로 바꾼다.
    function finish(changes) {
      setMessages((current) =>
        current.map((message) =>
          message.id === aiMessage.id ? { ...message, ...changes } : message,
        ),
      )
    }

    try {
      const { answer, grounded, sources, next_steps, terms } = await askQuestion(question)
      // messages는 이 질문을 보내기 전의 대화이다.
      const asked = [...messages.map((message) => message.text), question]
      const suggestions = findFollowUpQuestions(question, answer, asked)
      finish({ status: 'done', answer, grounded, sources, nextSteps: next_steps, terms, suggestions })
    } catch (error) {
      finish({ status: 'error', errorCode: error.code })
      // 다시 시도할 수 있게 질문을 입력창에 되돌린다. 새로 입력한 내용은 덮어쓰지 않는다.
      setDraft((current) => (current === '' ? question : current))
    } finally {
      isSending.current = false
      setIsLoading(false)
    }
  }

  return { messages, draft, setDraft, isLoading, sendQuestion }
}
