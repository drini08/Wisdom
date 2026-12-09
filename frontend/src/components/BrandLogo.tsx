type BrandLogoProps = {
  className?: string
  markOnly?: boolean
}

export function BrandMark({ className = '' }: { className?: string }) {
  return <svg className={`brand-mark ${className}`.trim()} viewBox="0 0 76 48" role="img" aria-label="Wisdom">
    <path fillRule="evenodd" d="M2 13 15 5 28 11v24L15 43 2 36V13Zm4 1 9-5 9 4-9 5-9-4Z" />
    <path className="brand-mark-accent" fillRule="evenodd" d="M24 13 37 5 50 11v24L37 43 24 36V13Zm4 1 9-5 9 4-9 5-9-4Z" />
    <path fillRule="evenodd" d="M46 13 59 5 72 11v24L59 43 46 36V13Zm4 1 9-5 9 4-9 5-9-4Z" />
  </svg>
}

export function BrandLogo({ className = '', markOnly = false }: BrandLogoProps) {
  return <span className={`brand-logo ${markOnly ? 'brand-logo-mark-only' : ''} ${className}`.trim()}>
    <BrandMark />
    {!markOnly && <span className="brand-logo-text">Wisdom<span>.</span></span>}
  </span>
}
