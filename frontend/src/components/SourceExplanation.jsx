import { useEffect, useState } from 'react'
import AnswerText from './AnswerText.jsx'
import { askSourceExplanation } from '../api.js'
import { GUIDES } from '../guideExplanations.js'
import { LAWS } from '../lawExplanations.js'
import { getErrorMessage } from '../utils/errors.js'
import { getLocation } from '../utils/source.js'

// 미리 쓴 설명 { summary, points, basis }를 문서 이름과 위치(제3조, p.22)로 찾는다. 없으면 null.
// 판례처럼 위치가 없는 문서는 'all'에 적어 두었다.
function findPrepared(source) {
  const document = [...LAWS, ...GUIDES].find(({ title }) => title === source.title)
  const section = document?.sections[getLocation(source) ?? 'all']
  return section ? { ...section, basis: document.basis } : null
}

// 근거 창의 "쉬운 설명". 미리 쓴 설명이 있으면 바로 보여 주고, 없으면 AI에게 묻는다.
export default function SourceExplanation({ source }) {
  const prepared = findPrepared(source)
  return (
    <section className="source-explanation">
      <h3 className="type-label-lg accent">쉬운 설명</h3>
      {prepared ? <PreparedExplanation {...prepared} /> : <AiExplanation source={source} />}
    </section>
  )
}

function PreparedExplanation({ summary, points, basis }) {
  return (
    <div className="source-explanation-body">
      <p className="type-title-md">{summary}</p>
      <ul className="source-explanation-list type-body-md">
        {points.map((point) => (
          <li key={point}>{point}</li>
        ))}
      </ul>
      <p className="type-label-sm muted">
        기준: {basis}. 미리 쓴 요약이라 빠진 조건이나 예외가 있을 수 있으니 정확한 내용은 원문을 확인해
        주세요.
      </p>
    </div>
  )
}

// 보낸 요청(Promise)을 근거별로 새로고침 전까지 기억한다. 창을 닫았다 다시 열어도 같은 요청을 또 보내지 않는다.
const requests = new Map()

function requestExplanation(key, source) {
  if (!requests.has(key)) {
    const request = askSourceExplanation(source)
    request.catch(() => requests.delete(key)) // 실패는 기억하지 않아야 다시 시도할 수 있다.
    requests.set(key, request)
  }
  return requests.get(key)
}

function AiExplanation({ source }) {
  const key = `${source.title}|${getLocation(source)}|${source.excerpt}`
  const [text, setText] = useState('')
  const [error, setError] = useState(null)
  const [attempt, setAttempt] = useState(1) // "다시 시도"를 누르면 1씩 늘어 아래 요청이 다시 실행된다.

  useEffect(() => {
    let isActive = true // 창을 닫은 뒤에 온 결과는 화면에 쓰지 않는다.
    setError(null)
    requestExplanation(key, source).then(
      (result) => isActive && setText(result),
      (reason) => isActive && setError(reason),
    )
    return () => {
      isActive = false
    }
  }, [key, attempt])

  if (text) {
    return (
      <div className="source-explanation-body type-body-md">
        <AnswerText text={text} />
        <p className="type-label-sm muted">
          AI가 방금 만든 설명이라 틀릴 수 있습니다. 정확한 내용은 원문을 확인해 주세요.
        </p>
      </div>
    )
  }

  if (error) {
    return (
      <>
        <p role="alert" className="type-body-sm">
          {getErrorMessage(error.code)}
        </p>
        <button
          type="button"
          className="outline-button type-label-md"
          onClick={() => setAttempt(attempt + 1)}
        >
          다시 시도
        </button>
      </>
    )
  }

  return (
    <div className="loading-status type-body-sm" role="status">
      <span className="spinner" aria-hidden="true" />
      <p>AI가 쉬운 설명을 만들고 있습니다.</p>
    </div>
  )
}
