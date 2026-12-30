// 누르면 바로 전송되는 질문 버튼 묶음. 첫 화면과 빈 챗봇에서 함께 쓴다.
export default function ExampleQuestions({ title, questions, disabled, onAsk }) {
  return (
    <div className="suggestions">
      <span className="type-label-sm muted">{title}</span>
      <div className="suggestions-list">
        {questions.map((question) => (
          <button
            key={question}
            type="button"
            className="suggestion type-body-sm"
            disabled={disabled}
            onClick={() => onAsk(question)}
          >
            {question}
          </button>
        ))}
      </div>
    </div>
  )
}
