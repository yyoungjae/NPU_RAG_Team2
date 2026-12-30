// 답변 문자열에서 "- "로 시작하는 줄은 목록으로, **글자**는 굵게 표시한다.
// 모두 React 텍스트로 넣으므로 답변에 HTML이 섞여 있어도 실행되지 않고 글자로 보인다.
export default function AnswerText({ text }) {
  const blocks = []
  for (const rawLine of text.split('\n')) {
    const line = rawLine.trim() // 모델은 목록 앞에 공백을 넣기도 한다.
    if (line === '') continue
    if (line.startsWith('- ')) {
      const lastBlock = blocks.at(-1)
      if (Array.isArray(lastBlock)) lastBlock.push(line.slice(2))
      else blocks.push([line.slice(2)])
    } else {
      blocks.push(line)
    }
  }

  return blocks.map((block, index) =>
    Array.isArray(block) ? (
      <ul key={index} className="answer-list">
        {block.map((item, itemIndex) => (
          <li key={itemIndex}>{renderBold(item)}</li>
        ))}
      </ul>
    ) : (
      <p key={index}>{renderBold(block)}</p>
    ),
  )
}

// split의 정규식에 괄호가 있어서, 홀수 번째 조각이 ** 사이의 글자이다.
function renderBold(text) {
  return text
    .split(/\*\*(.+?)\*\*/)
    .map((part, index) => (index % 2 === 1 ? <strong key={index}>{part}</strong> : part))
}
