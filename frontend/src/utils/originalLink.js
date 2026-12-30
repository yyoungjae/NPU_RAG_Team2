// 근거의 원문이 있는 공식 사이트 주소. 근거 창 아래의 링크에 쓴다.

// 생활법령 PDF의 주제 번호와 쪽 범위. 주제가 바뀌는 쪽은 두 주제에 모두 들어 있다.
// 2.3.1은 사이트 주소의 ccfNo=2, cciNo=3, cnpClsNo=1과 같다. csmSeq=629는 "주택임대차"이다.
const EASYLAW_TOPICS = [
  ['1.1.1', 5, 6],
  ['1.2.1', 6, 8],
  ['2.1.1', 9, 13],
  ['2.2.1', 13, 15],
  ['2.2.2', 15, 18],
  ['2.2.3', 18, 21],
  ['2.2.4', 21, 22],
  ['2.2.5', 22, 25],
  ['2.3.1', 25, 30],
  ['2.3.2', 31, 32],
  ['3.1.1', 33, 37],
  ['3.2.1', 38, 39],
  ['4.1.1', 40, 40],
  ['4.1.2', 40, 42],
  ['4.2.1', 42, 44],
  ['4.2.2', 44, 46],
  ['4.3.1', 46, 48],
  ['4.3.2', 48, 51],
  ['4.3.3', 51, 52],
  ['4.3.4', 52, 53],
  ['4.4.1', 53, 57],
  ['5.1.1', 58, 61],
  ['5.2.1', 61, 64],
  ['5.2.2', 64, 66],
  ['5.2.3', 66, 73],
  ['5.2.4', 73, 77],
  ['5.2.5', 77, 81],
  ['5.2.6', 81, 82],
  ['5.3.1', 82, 83],
  ['5.3.2', 83, 84],
  ['5.3.3', 84, 85],
]

function getEasylawLink({ page, excerpt }) {
  // 발췌문이 "2.3.1. 대항력…"처럼 주제 번호로 시작하면 그 번호가 가장 정확하다.
  const heading = excerpt.match(/^\d\.\d\.\d(?=\. )/)?.[0]
  const topics = EASYLAW_TOPICS.filter(([, first, last]) => first <= page && page <= last)
  const topic = heading ?? (topics.length === 1 ? topics[0][0] : null)
  // 어느 주제인지 정할 수 없으면 "주택임대차"의 첫 주제를 연다.
  const [chapter, section, item] = (topic ?? '1.1.1').split('.')
  return {
    url: `https://www.easylaw.go.kr/CSP/CnpClsMain.laf?csmSeq=629&ccfNo=${chapter}&cciNo=${section}&cnpClsNo=${item}`,
    label: topic ? '생활법령 사이트에서 이 주제 보기' : '생활법령 사이트에서 주택임대차 보기',
  }
}

// { url, label }을 돌려준다. 확인된 주소가 없는 안내서는 null.
export function getOriginalLink(source) {
  if (source.type === 'law' && source.article) {
    return {
      url: encodeURI(`https://www.law.go.kr/법령/${source.title}/${source.article}`),
      label: '국가법령정보센터에서 조문 전체 보기',
    }
  }
  // 판례는 제목에 있는 사건번호(99다9981)로 찾는다.
  const caseNumber = source.type === 'case' && source.title.match(/\d{2,4}[가-힣]{1,2}\d+/)?.[0]
  if (caseNumber) {
    return {
      url: encodeURI(`https://www.law.go.kr/판례/(${caseNumber})`),
      label: '국가법령정보센터에서 판결문 보기',
    }
  }
  if (source.type === 'easylaw') return getEasylawLink(source)
  return null
}
