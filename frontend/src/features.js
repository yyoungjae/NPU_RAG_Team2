// 팀 논의에 따라 켜고 끄는 기능 목록. false로 바꾸면 메뉴, 화면, 바로가기 카드가 함께 사라진다.
// 발표에서 실제 기능으로 오해하지 않도록 예시 데이터를 쓰는 기능은 모두 꺼 두었다.
// 챗봇은 기본 기능이라 여기에 없다.
export const FEATURES = {
  checklist: true, // 단계별 체크리스트. 안내서 내용을 쓰고 체크한 내용은 브라우저에만 저장한다
  workspace: false, // AI 안전 워크스페이스. 챗봇 하나만 쓰기로 해서 껐다
  documentUpload: false, // 내 문서 업로드. 백엔드 없음, 파일을 전송하지 않는 UI
  map: false, // 부동산 지도. 백엔드 없음, 예시 데이터
  risk: false, // 위험도 리포트. 백엔드 없음, 예시 데이터
  compare: false, // 매물 비교. 백엔드 없음, 예시 데이터
  sampleConversation: false, // 챗봇에 처음 보이는 예시 대화. 실제 AI 답변 아님
}

// 목록에 없는 이름(chatbot)은 항상 켜진 것으로 본다.
export function isEnabled(name) {
  return FEATURES[name] ?? true
}
