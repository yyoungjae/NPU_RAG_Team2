import Badge from '../components/Badge.jsx'
import Icon from '../components/Icon.jsx'
import PageHeader from '../components/PageHeader.jsx'
import { CHECKLIST_STAGES } from '../checklist.js'
import { useChecklist } from '../hooks/useChecklist.js'

const TOTAL = CHECKLIST_STAGES.reduce((sum, { items }) => sum + items.length, 0)

// 안내서의 점검 항목을 계약 단계별로 체크하는 화면
export default function ChecklistView({ hidden, isLoading, onAsk }) {
  const { checkedIds, toggle, reset } = useChecklist()

  function handleReset() {
    if (window.confirm('체크한 내용을 모두 지울까요?')) reset()
  }

  return (
    <section hidden={hidden} className="checklist">
      <PageHeader
        title="전세계약 단계별 체크리스트"
        tagIcon="checklist"
        tagText="안내서 기반"
        description="집을 찾을 때부터 입주한 뒤까지 확인할 일을 순서대로 점검하세요. 모르는 항목은 AI에게 바로 물어볼 수 있습니다."
      />

      <div className="checklist-body">
        <div className="checklist-progress">
          <div className="checklist-progress-row">
            <span className="type-title-lg primary">
              {TOTAL}개 중 {checkedIds.length}개 확인
            </span>
            <button
              type="button"
              className="checklist-reset type-label-md"
              disabled={checkedIds.length === 0}
              onClick={handleReset}
            >
              모두 지우기
            </button>
          </div>
          <progress aria-label="전체 진행률" max={TOTAL} value={checkedIds.length} />
          <p className="type-body-sm muted">
            출처: 전세사기 피해예방 종합안내서 앞부분 체크리스트. 체크한 내용은 이 브라우저에만 저장됩니다.
          </p>
        </div>

        {CHECKLIST_STAGES.map((stage, index) => (
          <Stage
            key={stage.id}
            number={index + 1}
            stage={stage}
            checkedIds={checkedIds}
            isLoading={isLoading}
            onToggle={toggle}
            onAsk={onAsk}
          />
        ))}
      </div>
    </section>
  )
}

function Stage({ number, stage, checkedIds, isLoading, onToggle, onAsk }) {
  const { title, items } = stage
  const doneCount = items.filter(({ id }) => checkedIds.includes(id)).length

  return (
    <section className="checklist-stage">
      <div className="checklist-stage-header">
        <h2 className="type-title-lg primary">
          {number}. {title}
        </h2>
        <Badge tone={doneCount === items.length ? 'success' : 'info'}>
          {doneCount} / {items.length}
        </Badge>
      </div>
      <ul className="checklist-items">
        {items.map((item) => (
          <li key={item.id} className="checklist-item">
            <label className="checklist-label">
              <input
                type="checkbox"
                checked={checkedIds.includes(item.id)}
                onChange={() => onToggle(item.id)}
              />
              <span className="checklist-text">
                <span className="checklist-title type-title-md">
                  {item.title}
                  {item.advanced && <Badge tone="purple">심화</Badge>}
                </span>
                <span className="type-body-sm muted">{item.how}</span>
                <span className="type-label-sm muted">안내서 {item.pages}쪽</span>
              </span>
            </label>
            {item.question && (
              <button
                type="button"
                title={item.question}
                aria-label={`AI에게 물어보기: ${item.question}`}
                className="checklist-ask type-label-md"
                disabled={isLoading}
                onClick={() => onAsk(item.question)}
              >
                <Icon name="forum" size={16} />
                <span>AI에게 물어보기</span>
              </button>
            )}
          </li>
        ))}
      </ul>
    </section>
  )
}
