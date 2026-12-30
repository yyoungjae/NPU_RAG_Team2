// Google Material Symbols 아이콘. name은 https://fonts.google.com/icons 의 아이콘 이름이다.
export default function Icon({ name, size, filled = false, className = '' }) {
  return (
    <span
      className={`material-symbols-outlined ${className}`}
      style={{ fontSize: size, fontVariationSettings: `'FILL' ${filled ? 1 : 0}` }}
      aria-hidden="true"
    >
      {name}
    </span>
  )
}
