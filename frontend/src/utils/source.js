// 근거(source)를 화면에 표시할 문구로 바꾼다.
// 기본 형식은 PRD 6장의 { id, type, title, article, page, excerpt }이다.
// publisher, issuer, fullText는 Stitch 예시 데이터에만 있는 선택 항목이다.

const TYPE_LABELS = { law: '법령', guide: '안내서', case: '판례', easylaw: '생활법령' }

// 법령은 조문, 안내서는 쪽수. 둘 다 없으면(앞부분 체크리스트) null.
export function getLocation(source) {
  if (source.article) return source.article
  if (source.page != null) return `p.${source.page}`
  return null
}

export function getIssuer(source) {
  return source.issuer ?? TYPE_LABELS[source.type]
}

export function getPublisher(source) {
  return source.publisher ?? TYPE_LABELS[source.type]
}

export function getFullText(source) {
  return source.fullText ?? source.excerpt
}
