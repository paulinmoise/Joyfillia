/** Your account: a person, head and shoulders, as on the bar of D1 (JF-26). Drawn like `ui/components/icons`. */
export function AccountIcon({ size = 18 }: { size?: number }) {
  return (
    <svg
      aria-hidden
      className="inline-block shrink-0"
      fill="none"
      height={size}
      stroke="currentColor"
      strokeLinecap="round"
      strokeLinejoin="round"
      strokeWidth={2}
      viewBox="0 0 24 24"
      width={size}
    >
      <circle cx="12" cy="8" r="4" />
      <path d="M4 20c1.5-3.5 4.4-5 8-5s6.5 1.5 8 5" />
    </svg>
  )
}
