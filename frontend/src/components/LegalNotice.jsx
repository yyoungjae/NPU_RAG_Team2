// 법률 자문이 아니라는 안내(PRD FR-8). 화면을 내려도 보이도록 CSS에서 위에 고정한다.
export default function LegalNotice() {
  return (
    <p className="legal-notice type-label-sm">
      이 서비스는 안내서와 법령을 바탕으로 한 정보 제공용이며, 법률 자문이 아닙니다.
    </p>
  )
}
