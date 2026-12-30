// 워크스페이스 화면의 Mock 데이터(Stitch 디자인 문구).

// kind: 'pdf' | 'file' (아이콘), status: 'sample' | 'added' (오른쪽 문구)
export const DOCUMENTS = [
  { id: 'doc-1', name: '아현동_등기부등본.pdf', kind: 'pdf', status: 'sample' },
  { id: 'doc-2', name: '표준임대차계약서_초안.pdf', kind: 'file', status: 'sample' },
]

export const WORKSPACE_SUMMARY = {
  conversation: {
    time: '오후 3:10',
    question: '업로드한 등기부등본 기준으로 근저당이 있는데 전세보증보험 가입이 가능한가요?',
    answer:
      '업로드하신 **아현동_등기부등본.pdf** 을구 기준 채권최고액(8,400만 원)과 전세보증금 합산액이 시세의 68%로 **70% 안전 기준 이내**이며, HUG 보증보험 가입 요건을 충족합니다.',
    sources: [
      {
        id: 1,
        type: 'guide',
        title: '아현동_등기부등본.pdf',
        modalTitle: '아현동_등기부등본.pdf (업로드 문서)',
        page: 3,
        publisher: '사용자 업로드',
        excerpt: '을구 1번 근저당 채권최고액 8,400만 원',
        fullText:
          '등기사항전부증명서(을구) 순위번호 1번: 근저당권설정 접수 제41203호, 채권최고액 금 84,000,000원. 선순위 채권과 임차보증금 합계가 시세의 70% 이하인지 확인이 완료되었습니다.',
      },
      {
        id: 2,
        type: 'guide',
        title: 'HUG 전세보증보험 기준',
        modalTitle: 'HUG 전세보증금반환보증 업무처리지침',
        page: 11,
        publisher: '주택도시보증공사',
        excerpt: '선순위 채권 60% 이내·총합 90% 이하 가입 가능',
        fullText:
          '선순위 채권금액이 주택가격의 60% 이내이고, 선순위 채권과 전세보증금의 합계가 주택가격(공시가격 140%)의 90% 이하인 경우 보증보험 가입 심사를 통과할 수 있습니다.',
      },
    ],
  },
  market: {
    area: '아현동 85 (84㎡)',
    jeonseAverage: '6억 8,000만',
    jeonseRatio: '64%',
    monthlyRent: '1억/195만',
  },
  risk: { propertyName: '마포 래미안 푸르지오 104동', warningCount: 1 },
  saved: [
    { name: '마포 래미안', score: '9.2' },
    { name: '공덕 자이', score: '8.7' },
    { name: '아현 트라팰리스', score: '6.8' },
  ],
}
