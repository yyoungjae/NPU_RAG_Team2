import Icon from './Icon.jsx'
import { isEnabled } from '../features.js'

// 맨 위 보라색 줄. 버튼은 아직 기능이 없어 비활성화했다.
export default function TopBar() {
  return (
    <header className="top-bar">
      <div className="top-bar-left">
        <div className="top-bar-brand">
          <Icon name="verified_user" size={22} filled />
          <span className="type-title-lg">전세안심</span>
        </div>
        {isEnabled('workspace') && (
          <div className="top-bar-workspace">
            <span className="type-label-sm">내 전세계약 워크스페이스</span>
            <Icon name="expand_more" size={16} />
          </div>
        )}
      </div>

      <div className="top-bar-right">
        <button type="button" disabled title="알림 (준비 중)" aria-label="알림" className="top-bar-button">
          <Icon name="notifications" size={20} />
        </button>
        <button type="button" disabled title="메시지 (준비 중)" aria-label="메시지" className="top-bar-button">
          <Icon name="mail" size={20} />
        </button>
        <button type="button" disabled title="도움말 (준비 중)" aria-label="도움말" className="top-bar-button">
          <Icon name="help" size={20} />
        </button>
        <div className="top-bar-account">
          <span className="type-label-sm">내 계약 관리</span>
          <span className="top-bar-avatar">
            <Icon name="person" size={16} />
          </span>
        </div>
      </div>
    </header>
  )
}
