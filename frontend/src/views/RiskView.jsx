import { useState } from 'react'
import Badge from '../components/Badge.jsx'
import Icon from '../components/Icon.jsx'
import { fetchRiskReport } from '../featureApi.js'
import { useFeatureData } from '../hooks/useFeatureData.js'

const FILTERS = [
  { category: 'all', label: '전체', tone: 'primary' },
  { category: 'risk', label: '위험 신호', tone: 'error' },
  { category: 'warning', label: '주의·특약', tone: 'warning' },
  { category: 'obligation', label: '권리관계', tone: 'info' },
  { category: 'safe', label: '안전 확인', tone: 'success' },
]

const SECTION_ICONS = { success: 'check_circle', warning: 'error_outline', error: 'warning' }

// 화면 4: 위험도 리포트
export default function RiskView({ hidden, onNavigate }) {
  const report = useFeatureData(fetchRiskReport)
  const [filter, setFilter] = useState('all')
  // 목차를 누르기 전에는 null이고, 위험 항목이 빨간 테두리로 강조된다.
  const [selectedSection, setSelectedSection] = useState(null)

  if (!report) return null

  const rows = report.rows.filter((row) => filter === 'all' || row.category === filter)

  function getSectionState(index, tone) {
    if (index === selectedSection) return 'is-selected'
    return selectedSection === null && tone === 'error' ? 'is-risk' : ''
  }

  return (
    <section hidden={hidden} className="risk">
      <div className="risk-header">
        <div className="risk-header-text">
          <h1 className="type-headline-lg">전세계약 위험도 상세 리포트</h1>
          <p className="type-body-md">{report.property}</p>
        </div>
        <button
          type="button"
          className="risk-ask-button type-label-md"
          onClick={() => onNavigate('chatbot')}
        >
          <Icon name="forum" size={18} />
          <span>AI에게 이 리포트 물어보기</span>
        </button>
      </div>

      <div className="risk-toolbar">
        <div className="risk-filters" role="group" aria-label="위험도 항목 필터">
          <span className="risk-filters-label type-label-sm">
            <Icon name="filter_alt" size={16} />
            <span>필터</span>
          </span>
          {FILTERS.map(({ category, label, tone }) => (
            <button
              key={category}
              type="button"
              aria-pressed={category === filter}
              className={`risk-filter tone-${tone} type-label-sm`}
              onClick={() => setFilter(category)}
            >
              {label}
            </button>
          ))}
        </div>
        <span className="type-mono-sm muted">기준일 {report.baseDate}</span>
      </div>

      <div className="risk-body">
        <aside className="risk-aside">
          <OverallRisk overall={report.overall} propertyName={report.propertyName} />

          <div className="risk-sections">
            <span className="risk-sections-title type-label-sm">
              리포트 섹션 ({report.sections.length})
            </span>
            <nav aria-label="리포트 목차">
              {report.sections.map(({ title, tone }, index) => (
                <button
                  key={title}
                  type="button"
                  className={`risk-section ${getSectionState(index, tone)}`}
                  onClick={() => setSelectedSection(index)}
                >
                  <span className="risk-section-name">
                    {tone === 'error' ? (
                      <span className="risk-section-dot" />
                    ) : (
                      <span className="type-mono-sm muted">0{index + 1}</span>
                    )}
                    <span className={tone === 'error' ? 'type-label-md' : 'type-body-sm'}>
                      {title}
                    </span>
                  </span>
                  <Icon name={SECTION_ICONS[tone]} size={16} className={`icon-${tone}`} />
                </button>
              ))}
            </nav>
          </div>
        </aside>

        <div className="risk-detail">
          <div className="risk-detail-title">
            <h2 className="type-headline-md">등기부등본 권리관계 및 임대인 구조</h2>
            <p className="type-body-sm">
              갑구(소유권) 및 을구(근저당·가압류·신탁) 내역과 보증금 회수 순위를 분석한 결과입니다.
            </p>
          </div>

          <article className="risk-card">
            <header className="risk-card-header">
              <div className="risk-card-title">
                <span className="risk-card-icon">
                  <Icon name="warning" size={20} />
                </span>
                <h3 className="type-title-lg">권리관계 및 선순위 채권 분석</h3>
              </div>
              <Badge tone="error">위험 1건 포함</Badge>
            </header>
            <div className="risk-counts">
              {report.counts.map(({ tone, text }) => (
                <Badge key={text} tone={tone}>
                  ● {text}
                </Badge>
              ))}
            </div>
            <div className="risk-table-wrap">
              <table className="table risk-table">
                <thead>
                  <tr className="type-label-sm">
                    <th>구분</th>
                    <th>항목 / 권리자</th>
                    <th>상세 분석 및 근거 인용</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((row) => (
                    <tr key={row.label}>
                      <td>
                        <Badge tone={row.tone} size="sm">
                          {row.label}
                        </Badge>
                      </td>
                      <td className="type-title-md">{row.subject}</td>
                      <td>
                        <p className="type-body-sm">{row.detail}</p>
                        <span className="risk-source type-mono-sm">{row.source}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </article>
        </div>
      </div>
    </section>
  )
}

function OverallRisk({ overall, propertyName }) {
  return (
    <div className="overall-risk">
      <div className="overall-risk-header">
        <span className="overall-risk-caption type-label-sm">OVERALL RISK</span>
        <span className="overall-risk-label type-label-sm">
          <Icon name="warning" size={14} />
          <span>{overall.label}</span>
        </span>
      </div>
      <div className="overall-risk-bar">
        {overall.levels.map(({ tone, percent }) => (
          <div key={tone} className={`bar-${tone}`} style={{ width: `${percent}%` }} />
        ))}
      </div>
      <div className="overall-risk-levels type-mono-sm">
        {overall.levels.map(({ tone, text }) => (
          <span key={tone} className={`level-${tone}`}>
            {text}
          </span>
        ))}
      </div>
      <div className="overall-risk-target">
        <span className="overall-risk-icon">
          <Icon name="apartment" size={18} />
        </span>
        <div>
          <span className="overall-risk-caption type-label-sm">분석 대상</span>
          <span className="type-body-sm">{propertyName}</span>
        </div>
      </div>
    </div>
  )
}
