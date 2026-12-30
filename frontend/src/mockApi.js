// Mock 응답. 실제 검색이나 답변 생성을 하지 않으며, 정해 둔 질문에만 고정된 답을 돌려준다.
// 형식은 tasks/prd-jeonse-rag.md 6장의 응답을 따른다.

const MOCK_DELAY_MS = 1500 // 로딩 상태를 눈으로 확인하기 위한 지연

// 실제 측정값과 헷갈리지 않도록 모델 이름은 mock, 시간은 0으로 둔다.
const MOCK_METRICS = { model: 'mock', retrieval_ms: 0, generation_ms: 0, total_ms: 0 }

// 질문에 keyword가 들어 있으면 해당 response를 돌려준다.
const GROUNDED_RESPONSES = [
  {
    keyword: '대항력',
    response: {
      answer:
        '[Mock 응답] 주택의 인도와 전입신고를 마친 다음 날 오전 0시부터 대항력이 생깁니다. [1][2]',
      grounded: true,
      sources: [
        {
          id: 1,
          type: 'law',
          title: '주택임대차보호법',
          article: '제3조',
          page: null,
          excerpt: '(Mock: 법령 원문 일부가 들어갈 자리)',
        },
        {
          id: 2,
          type: 'guide',
          title: '전세사기 피해예방 종합안내서',
          article: null,
          page: 22,
          excerpt: '(Mock: 안내서 원문 일부가 들어갈 자리)',
        },
      ],
      metrics: MOCK_METRICS,
    },
  },
  // 아래 두 답변과 근거는 Stitch 디자인의 예시 문구이다.
  {
    keyword: '말소 조건 특약',
    response: {
      answer:
        '[Mock 응답] 계약서 특약사항에 말소 기한과 불이행 시 계약 해지 및 위약금 조항을 구체적으로 명시해야 법적 효력이 명확해집니다. "임대인은 잔금 수령과 동시에 채권최고액 OOO원의 근저당권을 전액 상환·말소하며, 당일 말소접수증을 임차인에게 교부한다. 미이행 시 본 계약은 무효로 하고 임대인은 수령한 금원을 즉시 반환한다." 문구를 권장합니다.',
      grounded: true,
      sources: [
        {
          id: 1,
          type: 'guide',
          title: '표준주택임대차계약서 작성 안내서',
          article: null,
          page: 8,
          excerpt:
            '선순위 담보권 말소 조건 특약에는 이행 시점(잔금 지급과 동시)과 미이행 시 계약 해제 및 위약벌 조항을 반드시 병기한다.',
        },
        {
          id: 2,
          type: 'guide',
          title: '전세사기 예방 특약 사례집',
          article: null,
          page: 21,
          excerpt:
            '말소접수증 교부 의무와 당일 등기부등본 변동 금지 조항을 함께 두어 이중 저당 설정을 차단해야 한다.',
        },
      ],
      metrics: MOCK_METRICS,
    },
  },
  {
    keyword: '126%',
    response: {
      answer:
        '[Mock 응답] HUG 전세보증금반환보증 가입 시 전세보증금이 "주택가격(공동주택 공시가격 × 140%)의 90%" 이내여야 합니다. 즉 140% × 90% = 126%가 최대 보증한도가 되며, 이를 초과하는 고액 전세는 보증보험 가입이 거절될 수 있습니다.',
      grounded: true,
      sources: [
        {
          id: 1,
          type: 'guide',
          title: 'HUG 전세보증금반환보증 업무처리지침',
          article: null,
          page: 11,
          excerpt:
            '공동주택의 주택가격 산정 시 공시가격의 140%를 적용하고, 전세가율 90% 이하 요건을 곱하여 최종 126% 한도를 산출한다.',
        },
      ],
      metrics: MOCK_METRICS,
    },
  },
]

// 정해 둔 질문이 아니면 PRD 6장의 "근거가 없을 때" 형식으로 답한다.
const UNGROUNDED_RESPONSE = {
  answer:
    '[Mock 응답] 확인 필요: 입력하신 질문과 정확히 일치하는 법령 조문이나 공식 가이드라인이 지식베이스에서 충분히 확인되지 않았습니다. 정확한 판단을 위해 대한법률구조공단(132) 또는 전세피해지원센터 상담을 권장합니다.',
  grounded: false,
  sources: [],
  metrics: MOCK_METRICS,
}

export async function mockAskQuestion(question) {
  await new Promise((resolve) => setTimeout(resolve, MOCK_DELAY_MS))
  const matched = GROUNDED_RESPONSES.find(({ keyword }) => question.includes(keyword))
  return matched ? matched.response : UNGROUNDED_RESPONSE
}
