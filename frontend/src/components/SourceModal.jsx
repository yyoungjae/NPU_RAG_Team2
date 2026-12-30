import { useEffect, useRef, useState } from 'react'
import { fetchArticle } from '../api.js'
import Icon from './Icon.jsx'
import {
  findExcerpt,
  getFullText,
  getLocation,
  getPublisher,
  hasFullArticle,
} from '../utils/source.js'

// "조문 전체 보기"나 "근거 보기"를 누르면 뜨는 창
export default function SourceModal({ source, onClose }) {
  const location = getLocation(source)
  return (
    <div className="modal-backdrop">
      <div role="dialog" aria-modal="true" aria-labelledby="modal-title" className="modal">
        <header className="modal-header">
          <div className="modal-heading">
            <div className="modal-tags">
              <span className="modal-publisher type-label-sm">{getPublisher(source)}</span>
              {location && <span className="page-tag type-mono-sm">{location}</span>}
            </div>
            <h2 id="modal-title" className="modal-title type-headline-md">
              {source.modalTitle ?? source.title}
            </h2>
          </div>
          <button type="button" aria-label="원문 창 닫기" className="ghost-button" onClick={onClose}>
            <Icon name="close" size={20} />
          </button>
        </header>
        <div className="modal-content">
          {hasFullArticle(source) ? (
            <FullArticle source={source} />
          ) : (
            <p className="type-body-md">{getFullText(source)}</p>
          )}
        </div>
        <footer className="modal-footer">
          <button type="button" className="modal-close type-label-lg" onClick={onClose}>
            닫기
          </button>
        </footer>
      </div>
    </div>
  )
}

// 법령 조문 전체. 답변의 근거로 쓴 부분을 강조하고 그 위치로 스크롤한다.
function FullArticle({ source }) {
  const [state, setState] = useState({ status: 'loading' })
  const markRef = useRef(null)

  useEffect(() => {
    let isCurrent = true
    setState({ status: 'loading' })
    fetchArticle(source.title, source.article).then(
      (article) => isCurrent && setState({ status: 'done', article }),
      () => isCurrent && setState({ status: 'error' }),
    )
    return () => {
      isCurrent = false
    }
  }, [source.title, source.article])

  useEffect(() => {
    markRef.current?.scrollIntoView({ block: 'center' })
  }, [state])

  if (state.status === 'loading') {
    return <p className="type-body-md muted">조문을 불러오고 있습니다...</p>
  }
  if (state.status === 'error') {
    return (
      <>
        <p role="alert" className="type-body-sm muted">
          조문 전체를 불러오지 못해 근거로 쓴 부분만 보여 드립니다.
        </p>
        <p className="type-body-md">{source.excerpt}</p>
      </>
    )
  }

  const { text, effective_date: effectiveDate } = state.article
  const [start, end] = findExcerpt(text, source) ?? [0, 0]
  return (
    <>
      <p className="article-text type-body-md">
        {text.slice(0, start)}
        {end > start && <mark ref={markRef}>{text.slice(start, end)}</mark>}
        {text.slice(end)}
      </p>
      <p className="article-note type-body-sm muted">
        시행 {effectiveDate} · 국가법령정보센터 PDF에서 옮긴 글이라 띄어쓰기와 줄바꿈이 원본과 다를 수
        있습니다.{end > start && ' 색칠한 부분이 답변의 근거로 쓴 곳입니다.'}
      </p>
    </>
  )
}
