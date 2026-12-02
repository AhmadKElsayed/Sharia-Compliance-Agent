/** An eight-pointed star from two overlapping squares, a classic geometric motif. */
export function BrandMark({ className = "size-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 36 36" className={className} aria-hidden="true">
      <rect width="36" height="36" rx="9" className="fill-primary" />
      <g fill="none" stroke="var(--accent)" strokeWidth="1.9" strokeLinejoin="round">
        <rect x="10.5" y="10.5" width="15" height="15" />
        <rect x="10.5" y="10.5" width="15" height="15" transform="rotate(45 18 18)" />
      </g>
      <circle cx="18" cy="18" r="2.4" fill="var(--accent)" />
    </svg>
  );
}
