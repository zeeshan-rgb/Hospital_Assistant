export function Brand({ compact = false, onNavy = false }: { compact?: boolean; onNavy?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <svg viewBox="0 0 32 32" className="size-8 shrink-0" aria-hidden="true">
        <rect width="32" height="32" rx="9" fill="#0d9488" />
        <path d="M6 17h5l3-8 4 14 3-9 2 3h3" fill="none" stroke="#fff" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {!compact && <span className={`text-sm font-bold tracking-wide ${onNavy ? "text-white" : "text-ink"}`}>MEDINEXUS <span className={onNavy ? "text-teal-300" : "text-accent-ink"}>360</span></span>}
      {compact && <span className="sr-only">MEDINEXUS 360</span>}
    </span>
  );
}
