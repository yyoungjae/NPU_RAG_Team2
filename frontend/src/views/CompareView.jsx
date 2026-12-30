import { useState } from 'react'
import Badge from '../components/Badge.jsx'
import Icon from '../components/Icon.jsx'
import { isEnabled } from '../features.js'
import { fetchComparison } from '../featureApi.js'
import { useFeatureData } from '../hooks/useFeatureData.js'

// 화면 5: 저장한 매물 비교. 공유와 저장은 아직 기능이 없어 버튼을 비활성화했다.
export default function CompareView({ hidden, onNavigate }) {
  const comparison = useFeatureData(fetchComparison)
  const [isDiffOnly, setIsDiffOnly] = useState(false)
  const [removedIds, setRemovedIds] = useState([])

  if (!comparison) return null

  const cards = comparison.cards.filter((card) => !removedIds.includes(card.id))
  const rows = comparison.rows.filter((row) => !(isDiffOnly && row.isSame))

  return (
    <section hidden={hidden} className="compare">
      <div className="compare-body">
        <div className="compare-header">
          <div className="compare-heading">
            {isEnabled('map') && (
              <button
                type="button"
                className="compare-back type-label-sm"
                onClick={() => onNavigate('map')}
              >
                <Icon name="arrow_back" size={16} />
                <span>지도로 돌아가기</span>
              </button>
            )}
            <h1 className="type-display-md">저장한 매물 비교 및 관리</h1>
            <p className="type-body-md muted">
              관심 등록한 전세 매물 3곳의 보증금, 전세가율, 권리관계 및 안전 점수를 나란히 비교합니다.
            </p>
          </div>
          <div className="compare-actions">
            <button type="button" disabled title="준비 중" className="compare-share type-label-md">
              <Icon name="share" size={18} />
              <span>공유하기</span>
            </button>
            <button type="button" disabled title="준비 중" className="compare-save type-label-md">
              <Icon name="bookmark_added" size={18} />
              <span>비교 리포트 저장</span>
            </button>
          </div>
        </div>

        <div className="compare-tools">
          <div className="compare-tools-left">
            <button
              type="button"
              aria-pressed={isDiffOnly}
              className="tool-chip type-label-md"
              onClick={() => setIsDiffOnly(!isDiffOnly)}
            >
              <Icon name="tune" size={18} />
              <span>차이점만 보기</span>
              <span className={`diff-pill type-label-sm ${isDiffOnly ? 'is-on' : ''}`}>
                {isDiffOnly ? 'ON' : 'OFF'}
              </span>
            </button>
            <span className="tool-chip type-label-md">
              <Icon name="favorite" size={18} filled className="icon-error" />
              <span>관심 매물 강조</span>
            </span>
            <span className="tool-chip type-label-md">
              <Icon name="analytics" size={18} className="accent" />
              <span>AI 매물 인사이트</span>
              <span className="new-tag type-label-sm">NEW</span>
            </span>
          </div>
          {isEnabled('map') && (
            <button
              type="button"
              className="tool-chip is-link type-label-md"
              onClick={() => onNavigate('map')}
            >
              <Icon name="add" size={18} />
              <span>매물 추가</span>
            </button>
          )}
        </div>

        <div className="compare-cards">
          {cards.map((card) => (
            <CompareCard
              key={card.id}
              card={card}
              onRemove={() => setRemovedIds((current) => [...current, card.id])}
            />
          ))}
        </div>

        <div className="compare-table-wrap">
          <table className="table compare-table">
            <thead>
              <tr className="type-label-sm">
                <th>비교 항목</th>
                {comparison.columns.map((name) => (
                  <th key={name} className="primary">
                    {name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr key={row.label}>
                  <td className="type-label-md muted">{row.label}</td>
                  {row.cells.map(({ text, tone = 'default' }, index) => (
                    <td
                      key={comparison.columns[index]}
                      className={`${row.isNumeric ? 'type-mono-md' : 'type-body-sm'} cell-${tone}`}
                    >
                      {text}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </section>
  )
}

function CompareCard({ card, onRemove }) {
  const [isFavorite, setIsFavorite] = useState(card.isFavorite)

  return (
    <article className="compare-card">
      <div className="compare-card-photo">
        <img src={card.image} alt={card.imageAlt} />
        <span className={`compare-card-tag tag-${card.tag.color} type-label-sm`}>
          {card.tag.text}
        </span>
        <button
          type="button"
          aria-label="매물 제외"
          className="compare-card-remove"
          onClick={onRemove}
        >
          <Icon name="close" size={16} />
        </button>
      </div>
      <div className="compare-card-body">
        <div className="compare-card-info">
          <div className="compare-card-price">
            <span className="type-headline-md primary">{card.deposit}</span>
            <button
              type="button"
              aria-label="관심 등록"
              aria-pressed={isFavorite}
              className={`favorite-button ${isFavorite ? 'is-on' : ''}`}
              onClick={() => setIsFavorite(!isFavorite)}
            >
              <Icon name="favorite" size={18} filled={isFavorite} />
            </button>
          </div>
          <h2 className="type-title-md">{card.name}</h2>
          <p className="type-body-sm muted">{card.info}</p>
        </div>
        <div className="compare-card-footer">
          <Badge tone={card.status.tone} size="sm">
            {card.status.text}
          </Badge>
          <span className={`compare-card-score score-${card.status.tone} type-mono-md`}>
            안전점수 {card.score}/10
          </span>
        </div>
      </div>
    </article>
  )
}
