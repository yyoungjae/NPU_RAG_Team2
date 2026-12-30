import Icon from './Icon.jsx'
import { getFullText, getLocation, getPublisher } from '../utils/source.js'

// "원문 확인"을 누르면 뜨는 창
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
          <p className="type-body-md">{getFullText(source)}</p>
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
