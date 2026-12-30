import Badge from './Badge.jsx'
import Icon from './Icon.jsx'

// 오른쪽에 붙는 내 질문 말풍선
export default function UserMessage({ message }) {
  return (
    <div className="user-message">
      <div className="user-message-meta">
        {message.isSample && <Badge tone="warning">예시</Badge>}
        <span className="type-mono-sm muted">{message.time}</span>
        <span className="type-label-sm primary">내 질문</span>
        <span className="user-message-avatar">
          <Icon name="person" size={14} />
        </span>
      </div>
      <div className="user-message-bubble">
        <p className="type-body-md">{message.text}</p>
      </div>
    </div>
  )
}
