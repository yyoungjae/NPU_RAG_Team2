import { useEffect, useState } from 'react'

const SLOW_AFTER_SECONDS = 15 // 저장된 평가 결과의 전체 시간은 2~8초였다.

// 답변을 기다리는 동안 보이는 표시. 화면에 나타난 뒤 지난 시간을 1초마다 갱신한다.
export default function LoadingStatus() {
  const [seconds, setSeconds] = useState(0)

  useEffect(() => {
    const startedAt = Date.now()
    const timer = setInterval(() => {
      setSeconds(Math.floor((Date.now() - startedAt) / 1000))
    }, 1000)
    return () => clearInterval(timer) // 답변이 와서 이 표시가 사라지면 타이머도 멈춘다.
  }, [])

  return (
    <div className="ai-message-status loading-status type-body-md">
      <span className="spinner" aria-hidden="true" />
      <p>
        {seconds < SLOW_AFTER_SECONDS
          ? '안내서와 법령을 찾아 답변을 준비하고 있습니다.'
          : '평소보다 오래 걸리고 있습니다. 조금만 더 기다려 주세요.'}
      </p>
      {/* 화면 낭독기가 1초마다 읽지 않게 숨긴다. */}
      <span className="type-mono-sm muted" aria-hidden="true">
        {seconds}초
      </span>
    </div>
  )
}
