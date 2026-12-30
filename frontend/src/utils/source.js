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

// 조문 전체를 볼 수 있는 근거인지. Stitch 예시 데이터는 fullText를 그대로 보여 준다.
export function hasFullArticle(source) {
  return source.type === 'law' && Boolean(source.article) && !source.fullText
}

// 원문 가운데 관련 문장만 보여 주는 근거인지. 문장이 끊기지 않아 "…"가 없으므로 글로 알린다.
export function isPartial(source) {
  return source.type !== 'law' && !source.fullText
}

// 조문에서 근거로 쓴 부분의 [시작, 끝]. 띄어쓰기가 달라도 찾고, 없으면 null.
export function findExcerpt(text, source) {
  const positions = []
  let compact = ''
  for (let i = 0; i < text.length; i += 1) {
    if (/\s/.test(text[i])) continue
    compact += text[i]
    positions.push(i)
  }
  const normalize = (value) => value.replace(/\s/g, '')
  let quote = normalize(source.excerpt).replace(/^…|…$/g, '')
  // 주택임대차보호법이 아닌 법령의 근거에는 조문 앞에 법령명이 붙어 있다.
  const title = normalize(source.title)
  if (quote.startsWith(`${title}제`)) quote = quote.slice(title.length)
  // 조문 중간을 인용해도 근거 앞에 "제3조(대항력 등)" 같은 제목이 붙어 있다.
  const heading = normalize(text.split('\n')[0])
  if (quote.startsWith(heading)) quote = quote.slice(heading.length)
  const start = quote === '' ? -1 : compact.indexOf(quote)
  if (start === -1) return null
  return [positions[start], positions[start + quote.length - 1] + 1]
}

export function getFullText(source) {
  return source.fullText ?? source.excerpt
}
