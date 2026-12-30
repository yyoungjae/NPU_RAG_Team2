// 아직 백엔드가 없는 기능의 창구. 지금은 모두 Mock 데이터를 돌려준다.
// 백엔드가 생기면 화면은 그대로 두고, 해당 함수 안만 fetch 호출로 바꾼다.
// AI 질문(POST /api/ask)은 이 파일이 아니라 api.js가 담당한다.

import { COMPARISON } from './mocks/comparison.js'
import { PROPERTIES } from './mocks/properties.js'
import { RISK_REPORT } from './mocks/riskReport.js'
import { DOCUMENTS, WORKSPACE_SUMMARY } from './mocks/workspace.js'

export async function fetchDocuments() {
  return DOCUMENTS
}

// 파일을 실제로 전송하거나 색인하지 않는다. 화면 목록에 표시할 정보만 만든다.
export async function uploadDocument(file) {
  return { id: crypto.randomUUID(), name: file.name, kind: 'file', status: 'added' }
}

export async function fetchWorkspaceSummary() {
  return WORKSPACE_SUMMARY
}

export async function fetchProperties() {
  return PROPERTIES
}

export async function fetchRiskReport() {
  return RISK_REPORT
}

export async function fetchComparison() {
  return COMPARISON
}
