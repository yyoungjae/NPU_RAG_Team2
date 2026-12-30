import { useState } from 'react'
import Badge from '../components/Badge.jsx'
import Icon from '../components/Icon.jsx'
import MapBackground from '../components/MapBackground.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { fetchProperties } from '../featureApi.js'
import { useFeatureData } from '../hooks/useFeatureData.js'

const PROPERTY_TYPES = ['전체', '아파트', '오피스텔', '빌라']

// 보증금 단위는 억 원
const PRICE_FILTERS = {
  all: { label: '전체 금액', matches: () => true },
  under4: { label: '4억 이하', matches: (amount) => amount <= 4 },
  '4to6': { label: '4억 ~ 6억', matches: (amount) => amount > 4 && amount <= 6 },
  over6: { label: '6억 이상', matches: (amount) => amount > 6 },
}

// 화면 3: 부동산 지도. 실제 지도 서비스가 아니라 디자인의 지도 그림이다.
export default function MapView({ hidden, onNavigate }) {
  const properties = useFeatureData(fetchProperties) ?? []
  const [searchText, setSearchText] = useState('서울시 마포구 아현동')
  const [type, setType] = useState('전체')
  const [price, setPrice] = useState('all')
  const [selectedId, setSelectedId] = useState('p1')
  const [isCardOpen, setIsCardOpen] = useState(true)

  // 필터 결과와 선택된 매물은 위 상태에서 계산할 수 있으므로 따로 저장하지 않는다.
  const filtered = properties.filter(
    (property) =>
      (type === '전체' || property.type === type) &&
      PRICE_FILTERS[price].matches(property.depositAmount),
  )
  const selected = filtered.find((property) => property.id === selectedId) ?? filtered[0]

  function selectProperty(id) {
    setSelectedId(id)
    setIsCardOpen(true)
  }

  function changeType(nextType) {
    setType(nextType)
    setIsCardOpen(true)
  }

  function changePrice(event) {
    setPrice(event.target.value)
    setIsCardOpen(true)
  }

  return (
    <section hidden={hidden} className="map-view">
      <PageHeader
        title="전세안심 · 부동산 지도"
        tagIcon="shield"
        tagText="예시 데이터"
        description="원하는 지역이나 주소를 검색하고 지도 마커를 눌러 주변 매물의 전세 안전도와 상세 정보를 확인하세요."
      />

      <div className="map-toolbar">
        {/* 검색은 아직 기능이 없어 버튼을 비활성화했다. */}
        <div className="map-search">
          <label className="map-search-field">
            <span className="sr-only">지역 및 주소 검색</span>
            <Icon name="search" size={20} className="map-search-icon" />
            <input
              type="search"
              placeholder="구, 동, 지하철역 또는 아파트명 검색"
              className="type-body-md"
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
            />
          </label>
          <button
            type="button"
            disabled
            title="준비 중"
            className="map-search-button type-label-lg"
          >
            검색
          </button>
        </div>

        <div className="map-filters">
          <div className="map-filter" role="group" aria-label="매물 유형 필터">
            <span className="map-filter-label type-label-sm">유형</span>
            {PROPERTY_TYPES.map((item) => (
              <button
                key={item}
                type="button"
                aria-pressed={item === type}
                className={`type-filter type-label-md ${item === type ? 'is-active' : ''}`}
                onClick={() => changeType(item)}
              >
                {item}
              </button>
            ))}
          </div>
          <div className="map-filter-divider" />
          <div className="map-filter" role="group" aria-label="전세 보증금 필터">
            <span className="map-filter-label type-label-sm">보증금</span>
            <select
              aria-label="보증금 범위"
              className="price-filter type-label-md"
              value={price}
              onChange={changePrice}
            >
              {Object.entries(PRICE_FILTERS).map(([value, { label }]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="map-layout">
        <div className="map-canvas">
          <MapBackground />
          {filtered.map((property) => (
            <button
              key={property.id}
              type="button"
              style={{ top: property.top, left: property.left }}
              className={`map-marker marker-${property.tone} ${property === selected ? 'is-selected' : ''}`}
              onClick={() => selectProperty(property.id)}
            >
              <span className="type-label-sm">{property.type}</span>
              <span className="map-marker-price type-mono-sm">{property.deposit.split(' ')[0]}</span>
            </button>
          ))}
          {selected && isCardOpen && (
            <PropertyCard
              property={selected}
              onClose={() => setIsCardOpen(false)}
              onAsk={() => onNavigate('chatbot')}
            />
          )}
        </div>

        <aside className="property-panel">
          <div className="property-panel-header">
            <div className="property-panel-title">
              <h2 className="type-title-lg primary">주변 부동산 목록</h2>
              <span role="status" className="property-count type-mono-sm">
                {filtered.length}
              </span>
            </div>
            <span className="type-label-sm muted">안전도 순</span>
          </div>
          <div className="property-list">
            {filtered.map((property) => (
              <button
                key={property.id}
                type="button"
                className={`property-item ${property === selected ? 'is-selected' : ''}`}
                onClick={() => selectProperty(property.id)}
              >
                <span className="property-item-row is-top">
                  <span className="type-title-md">{property.name}</span>
                  <Badge tone={property.tone}>{property.status}</Badge>
                </span>
                <span className="property-item-row">
                  <span className="type-body-sm muted">
                    {property.type} · {property.area}
                  </span>
                  <span className="property-item-price type-mono-md">{property.deposit}</span>
                </span>
                <span className="type-body-sm muted">{property.checks[0]}</span>
              </button>
            ))}
          </div>
        </aside>
      </div>
    </section>
  )
}

function PropertyCard({ property, onClose, onAsk }) {
  return (
    <article className="property-card">
      <header className="property-card-header">
        <div className="property-card-heading">
          <div className="property-card-status">
            <Badge tone={property.tone}>{property.status}</Badge>
            <span className="type-mono-sm accent">전세가율 {property.ratio}</span>
          </div>
          <h3 className="type-title-lg">{property.name}</h3>
          <p className="type-body-sm muted">
            {property.address} · {property.type} {property.area}
          </p>
        </div>
        <button type="button" aria-label="정보 카드 닫기" className="ghost-button" onClick={onClose}>
          <Icon name="close" size={18} />
        </button>
      </header>
      <div className="property-card-prices">
        <div>
          <span className="type-label-sm muted">전세 보증금</span>
          <span className="type-title-md primary">{property.deposit}</span>
        </div>
        <div>
          <span className="type-label-sm muted">추정 매매 시세</span>
          <span className="type-title-md">{property.marketPrice}</span>
        </div>
      </div>
      <div className="property-card-checks">
        {property.checks.map((check) => (
          <div key={check} className="type-body-sm">
            <Icon name="check_circle" size={16} />
            <span>{check}</span>
          </div>
        ))}
      </div>
      <button type="button" className="property-card-button type-label-lg" onClick={onAsk}>
        <Icon name="forum" size={18} />
        <span>AI 챗봇으로 안전성 상담하기</span>
      </button>
    </article>
  )
}
