import Icon from './Icon.jsx'
import SourceExplanation from './SourceExplanation.jsx'
import { getFullText, getLocation, getPublisher } from '../utils/source.js'
import { getOriginalLink } from '../utils/originalLink.js'

// "근거 자세히 보기"를 누르면 뜨는 창. 백엔드가 보내는 excerpt는 원문의 일부(최대 200자)이다.
export default function SourceModal({ source, onClose }) {
  const location = getLocation(source)
  const originalLink = getOriginalLink(source)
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
          <button type="button" aria-label="근거 창 닫기" className="ghost-button" onClick={onClose}>
            <Icon name="close" size={20} />
          </button>
        </header>
        <div className="modal-content">
          <span className="type-label-sm muted">문서에서 발췌한 내용</span>
          <p className="type-body-md">{getFullText(source)}</p>
        </div>
        <SourceExplanation source={source} />
        <footer className="modal-footer">
          {originalLink && (
            <a
              href={originalLink.url}
              target="_blank"
              rel="noreferrer"
              className="modal-link type-label-lg"
            >
              {originalLink.label}
              <Icon name="open_in_new" size={16} />
            </a>
          )}
          <button type="button" className="modal-close type-label-lg" onClick={onClose}>
            닫기
          </button>
        </footer>
      </div>
    </div>
  )
}
