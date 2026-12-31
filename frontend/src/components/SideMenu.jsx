import { isEnabled } from '../features.js'

const MENU_GROUPS = [
  {
    title: 'AI 법률 · 문서 상담',
    items: [
      { view: 'workspace', label: 'AI 안전 워크스페이스', tag: 'RAG' },
      { view: 'chatbot', label: 'AI 전세계약 챗봇' },
      { view: 'checklist', label: '단계별 체크리스트' },
    ],
  },
  {
    title: '지도 · 가격 비교',
    items: [{ view: 'map', label: '주변 안전등급 지도' }],
  },
  {
    title: '위험도 분석 · 매물 관리',
    items: [
      { view: 'risk', label: '전세계약 위험도 분석' },
      { view: 'compare', label: '저장한 매물 비교 · 관리' },
    ],
  },
]

// 꺼진 기능을 빼고, 항목이 남지 않은 묶음은 제목도 없앤다.
const VISIBLE_GROUPS = MENU_GROUPS.map((group) => ({
  ...group,
  items: group.items.filter(({ view }) => isEnabled(view)),
})).filter((group) => group.items.length > 0)

// 글자 메뉴. 화면 너비가 1024px보다 좁으면 CSS에서 숨긴다.
export default function SideMenu({ currentView, onNavigate }) {
  return (
    <aside aria-label="세부 메뉴" className="side-menu">
      <h2 className="side-menu-title type-headline-md">전세안심</h2>
      <nav className="side-menu-nav">
        {VISIBLE_GROUPS.map((group) => (
          <div key={group.title} className="side-menu-group">
            <span className="side-menu-group-title type-label-sm">{group.title}</span>
            {group.items.map(({ view, label, tag }) => {
              const isActive = view === currentView
              return (
                <button
                  key={view}
                  type="button"
                  aria-current={isActive ? 'page' : undefined}
                  className={`side-menu-item ${isActive ? 'is-active type-label-md' : 'type-body-sm'}`}
                  onClick={() => onNavigate(view)}
                >
                  <span>{label}</span>
                  {tag && <span className="side-menu-tag type-label-sm">{tag}</span>}
                </button>
              )
            })}
          </div>
        ))}
      </nav>
    </aside>
  )
}
