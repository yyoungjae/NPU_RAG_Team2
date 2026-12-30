// 둥근 상태 표시. tone: 'success' | 'warning' | 'error' | 'info' | 'purple'
// size: 'sm'은 위아래 여백 2px, 'md'는 4px
export default function Badge({ tone, size = 'md', children }) {
  return <span className={`badge badge-${size} tone-${tone} type-label-sm`}>{children}</span>
}
