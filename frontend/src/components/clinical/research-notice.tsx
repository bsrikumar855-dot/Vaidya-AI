/** Shown on every page and never dismissible (SAFE-12, MEDICAL_SAFETY_POLICY). */
export function ResearchNotice() {
  return (
    <p
      role="note"
      className="sticky top-0 z-30 border-b border-line bg-surface px-4 py-2 text-center text-sm text-ink"
    >
      <strong className="font-semibold text-warning">Research and educational use only.</strong> Not
      a medical device and not for diagnosis or treatment.
    </p>
  );
}
