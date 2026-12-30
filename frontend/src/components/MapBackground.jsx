import Icon from './Icon.jsx'

// 디자인의 지도 그림과 지도 조작 버튼. 실제 지도 API를 붙일 때 이 컴포넌트를 교체한다.
export default function MapBackground() {
  return (
    <>
      <div className="map-drawing" aria-hidden="true">
        <div className="map-block map-block-1" />
        <div className="map-block map-block-2" />
        <div className="map-block map-block-3" />
        <div className="map-block map-block-4" />
        <div className="map-park type-label-sm">효창공원</div>
        <div className="map-road map-road-1" />
        <div className="map-road map-road-2" />
        <div className="map-road map-road-3" />
        <div className="map-district type-label-sm">마포구 아현동</div>
        <Station className="map-station-1" line="2" name="아현역" />
        <Station className="map-station-2" line="5" name="애오개역" />
        <Station className="map-station-3" line="6" name="공덕역" />
      </div>

      <div className="map-controls">
        <div className="map-kind">
          <button type="button" className="is-active type-label-sm">
            일반지도
          </button>
          <button type="button" disabled title="준비 중" className="type-label-sm">
            스카이뷰
          </button>
        </div>
        <div className="map-zoom">
          <button type="button" disabled title="준비 중" aria-label="지도 확대">
            <Icon name="add" size={18} />
          </button>
          <button type="button" disabled title="준비 중" aria-label="지도 축소">
            <Icon name="remove" size={18} />
          </button>
        </div>
      </div>
    </>
  )
}

function Station({ className, line, name }) {
  return (
    <div className={`map-station ${className}`}>
      <span className="map-station-line type-mono-sm">{line}</span>
      <span className="type-label-sm">{name}</span>
    </div>
  )
}
