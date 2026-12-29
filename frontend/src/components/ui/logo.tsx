import Link from "next/link";

/** Two traces of evidence meeting in one supported finding; the joint also reads as a V. */
export function Logo({ compact = false }: { compact?: boolean }) {
  return (
    <Link href="/" className="flex items-center gap-2.5 text-ink" aria-label="Vaidya AI home">
      <svg viewBox="0 0 24 24" className="size-7 shrink-0" aria-hidden="true" fill="none">
        <path d="M4 5 12 19" className="stroke-primary" strokeWidth="2.5" strokeLinecap="round" />
        <path d="M20 5 12 19" className="stroke-accent" strokeWidth="2.5" strokeLinecap="round" />
        <circle cx="12" cy="19" r="3" className="fill-ink" />
      </svg>
      {!compact && <span className="text-lg font-semibold tracking-tight">Vaidya AI</span>}
    </Link>
  );
}
