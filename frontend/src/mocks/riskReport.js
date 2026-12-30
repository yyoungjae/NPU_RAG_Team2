// 위험도 리포트 화면의 Mock 데이터(Stitch 디자인 값).

export const RISK_REPORT = {
  property: '서울시 마포구 아현동 85 · 마포 래미안 푸르지오 104동 1204호 (전세 6억 8,000만 원)',
  propertyName: '마포 래미안 푸르지오 104동',
  baseDate: '2026.12.29',
  overall: {
    label: '주의 필요',
    // percent: 막대그래프에서 차지하는 너비
    levels: [
      { tone: 'error', text: '위험 1건', percent: 15 },
      { tone: 'warning', text: '주의 2건', percent: 25 },
      { tone: 'success', text: '안전 5건', percent: 60 },
    ],
  },
  sections: [
    { title: '매물 · 보증금 개요', tone: 'success' },
    { title: '전세가율 · 시세 적정성', tone: 'success' },
    { title: '등기부등본 권리관계', tone: 'error' },
    { title: '임대인 · 세금 체납 여부', tone: 'warning' },
    { title: '필수 특약 및 보증보험', tone: 'success' },
  ],
  counts: [
    { tone: 'error', text: '위험 1건' },
    { tone: 'info', text: '권리확인 3건' },
    { tone: 'warning', text: '특약필요 2건' },
    { tone: 'success', text: '안전확인 4건' },
  ],
  // category: 위쪽 필터 버튼이 비교하는 값
  rows: [
    {
      category: 'safe',
      tone: 'success',
      label: '소유권 일치',
      subject: '김OO (임대인 본인)',
      detail:
        '등기부등본 갑구 최종 소유자와 건축물대장 소유자 명의가 100% 일치하며, 신탁등기 또는 압류 이력이 없습니다.',
      source: '출처 2건 · 갑구 p.1',
    },
    {
      category: 'risk',
      tone: 'error',
      label: '선순위 근저당',
      subject: 'OO은행 (8,400만 원)',
      detail:
        '을구 순위번호 1번 근저당권이 설정되어 있습니다. 시세 대비 합산 비율은 68%로 안전 범위이나, 잔금일 말소 또는 감액 특약이 권장됩니다.',
      source: '출처 3건 · 을구 p.3',
    },
    {
      category: 'warning',
      tone: 'warning',
      label: '특약 권장',
      subject: '대항력 효력 발생일',
      detail:
        '전입신고 효력은 익일 0시에 발생하므로, 잔금 지급 당일 및 익일까지 추가 담보 설정 금지 특약과 위약금 조항을 명시하세요.',
      source: '출처 1건 · 임대차법 제3조',
    },
    {
      category: 'obligation',
      tone: 'info',
      label: '보증보험',
      subject: 'HUG 전세보증보험',
      detail:
        '공동주택 공시가격의 126% 기준 및 선순위 채권 60% 이하 요건을 모두 충족하여 보증보험 가입이 가능합니다.',
      source: '출처 2건 · HUG 지침 p.11',
    },
  ],
}
