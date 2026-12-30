import Icon from './Icon.jsx'

// 챗봇과 지도 화면의 흰색 제목 줄
export default function PageHeader({ title, tagIcon, tagText, description }) {
  return (
    <header className="page-header">
      <div className="page-header-main">
        <div className="page-header-title">
          <h1 className="type-headline-md primary">{title}</h1>
          <span className="page-header-tag">
            <Icon name={tagIcon} size={14} />
            <span className="type-label-sm">{tagText}</span>
          </span>
        </div>
        <p className="type-body-sm muted">{description}</p>
      </div>
      <span className="page-header-note type-label-md">2026년 최신 법령 반영</span>
    </header>
  )
}
