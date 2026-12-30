import Icon from './Icon.jsx'
import { getIssuer, getLocation, hasFullArticle, isPartial } from '../utils/source.js'

// 답변의 근거 문서 카드. source는 /api/ask 응답의 sources 배열 항목 하나이다.
export default function SourceCard({ source, showNumber, onOpen }) {
  const location = getLocation(source)
  return (
    <article className="source-card">
      <div className="source-card-main">
        <header className="source-card-header">
          <div className="source-card-title">
            <Icon name={['law', 'case'].includes(source.type) ? 'gavel' : 'description'} size={18} />
            <h3 className="type-title-md">
              {showNumber && `[${source.id}] `}
              {source.title}
            </h3>
          </div>
          {location && <span className="page-tag type-mono-sm">{location}</span>}
        </header>
        <blockquote className="source-card-quote type-body-sm">"{source.excerpt}"</blockquote>
      </div>
      <footer className="source-card-footer">
        <span className="type-label-sm muted">
          {getIssuer(source)}
          {isPartial(source) && ' · 일부 발췌'}
        </span>
        <button type="button" className="source-card-button type-label-sm" onClick={onOpen}>
          <Icon name="article" size={15} />
          <span>{hasFullArticle(source) ? '조문 전체 보기' : '근거 자세히 보기'}</span>
        </button>
      </footer>
    </article>
  )
}
