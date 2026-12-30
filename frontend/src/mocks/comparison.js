// 매물 비교 화면의 Mock 데이터(Stitch 디자인 값).
import livingRoom from '../assets/image_1.png'
import kitchen from '../assets/image_2.png'
import studio from '../assets/image_3.png'

export const COMPARISON = {
  cards: [
    {
      id: 'c1',
      image: livingRoom,
      imageAlt: '마포 래미안 푸르지오 거실',
      tag: { text: '최고 안전', color: 'blue' },
      deposit: '전세 6억 8,000만',
      name: '마포 래미안 푸르지오 104동',
      info: '서울시 마포구 아현동 85 · 방 3 · 욕실 2 · 84㎡',
      status: { text: 'HUG 가입 가능', tone: 'success' },
      score: '9.2',
      isFavorite: true,
    },
    {
      id: 'c2',
      image: kitchen,
      imageAlt: '공덕 자이 주방',
      tag: { text: '입지 우수', color: 'green' },
      deposit: '전세 5억 4,000만',
      name: '공덕 자이 203동',
      info: '서울시 마포구 아현동 329 · 방 2 · 욕실 2 · 59㎡',
      status: { text: '선순위 0원', tone: 'success' },
      score: '8.7',
      isFavorite: false,
    },
    {
      id: 'c3',
      image: studio,
      imageAlt: '아현역 트라팰리스 오피스텔',
      tag: { text: '특약 확인', color: 'purple' },
      deposit: '전세 3억 2,000만',
      name: '아현역 트라팰리스 오피스텔',
      info: '서울시 마포구 마포대로 173 · 방 1 · 욕실 1 · 36㎡',
      status: { text: '근저당 8,000만', tone: 'warning' },
      score: '6.8',
      isFavorite: false,
    },
  ],
  columns: ['마포 래미안 푸르지오', '공덕 자이 203동', '아현역 트라팰리스'],
  // isSame: true인 행은 "차이점만 보기"를 켜면 숨긴다.
  rows: [
    {
      label: '전세가율',
      isSame: false,
      isNumeric: true,
      cells: [
        { text: '64% (안전)', tone: 'success' },
        { text: '61% (안전)', tone: 'success' },
        { text: '78% (주의)', tone: 'warning' },
      ],
    },
    {
      label: '선순위 근저당',
      isSame: false,
      cells: [
        { text: '없음 (0원)' },
        { text: '없음 (0원)' },
        { text: '8,000만 원 (말소 필요)', tone: 'warning' },
      ],
    },
    {
      label: 'HUG 보증보험',
      isSame: true,
      cells: [
        { text: '가입 가능', tone: 'success' },
        { text: '가입 가능', tone: 'success' },
        { text: '조건부 가능', tone: 'success' },
      ],
    },
    {
      label: 'AI 권장 조치',
      isSame: false,
      cells: [
        { text: '표준 특약으로 계약 진행' },
        { text: '표준 특약으로 계약 진행' },
        { text: '근저당 말소 특약 필수', tone: 'accent' },
      ],
    },
  ],
}
