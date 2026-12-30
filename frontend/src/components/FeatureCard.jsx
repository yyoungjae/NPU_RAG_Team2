// 워크스페이스 아래쪽 카드. aside는 제목 오른쪽 요소, children은 설명 문장이다.
export default function FeatureCard({ title, aside, buttonText, onOpen, children }) {
  return (
    <article className="feature-card">
      <div className="feature-card-main">
        <div className="feature-card-header">
          <h3 className="type-title-lg">{title}</h3>
          {aside}
        </div>
        <p className="type-body-sm muted">{children}</p>
      </div>
      <div>
        <button type="button" className="outline-button type-label-md" onClick={onOpen}>
          {buttonText}
        </button>
      </div>
    </article>
  )
}
