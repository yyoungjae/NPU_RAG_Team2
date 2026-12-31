import Icon from './Icon.jsx'
import { isEnabled } from '../features.js'

const RAIL_ITEMS = [
  { view: 'workspace', icon: 'home', title: 'AI 전세계약 워크스페이스' },
  { view: 'chatbot', icon: 'forum', title: 'AI 전세계약 챗봇' },
  { view: 'checklist', icon: 'checklist', title: '단계별 체크리스트' },
  { view: 'map', icon: 'map', title: '부동산 지도' },
  { view: 'risk', icon: 'analytics', title: '전세계약 위험도 상세 분석' },
  { view: 'compare', icon: 'compare_arrows', title: '저장한 매물 비교·관리' },
]

// 맨 왼쪽 아이콘 메뉴
export default function IconRail({ currentView, onNavigate }) {
  return (
    <aside aria-label="빠른 이동" className="icon-rail">
      {RAIL_ITEMS.filter(({ view }) => isEnabled(view)).map(({ view, icon, title }) => {
        const isActive = view === currentView
        return (
          <button
            key={view}
            type="button"
            title={title}
            aria-label={title}
            aria-current={isActive ? 'page' : undefined}
            className={`icon-rail-button ${isActive ? 'is-active' : ''}`}
            onClick={() => onNavigate(view)}
          >
            <Icon name={icon} size={20} filled={isActive} />
          </button>
        )
      })}
    </aside>
  )
}
