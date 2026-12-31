import { useState } from 'react'
import { CHECKLIST_STAGES } from '../checklist.js'

const STORAGE_KEY = 'jeonse-checklist'
const ITEM_IDS = new Set(CHECKLIST_STAGES.flatMap(({ items }) => items.map(({ id }) => id)))

// 저장된 값이 없거나 망가졌으면 빈 목록으로 시작한다.
function load() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    return Array.isArray(saved) ? saved.filter((id) => ITEM_IDS.has(id)) : []
  } catch {
    return []
  }
}

// 체크한 항목의 id만 이 브라우저에 저장한다. 서버로는 보내지 않는다.
export function useChecklist() {
  const [checkedIds, setCheckedIds] = useState(load)

  function save(ids) {
    setCheckedIds(ids)
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(ids))
    } catch {
      // 저장할 수 없는 브라우저에서도 화면에서는 계속 쓸 수 있다.
    }
  }

  function toggle(id) {
    save(checkedIds.includes(id) ? checkedIds.filter((other) => other !== id) : [...checkedIds, id])
  }

  return { checkedIds, toggle, reset: () => save([]) }
}
