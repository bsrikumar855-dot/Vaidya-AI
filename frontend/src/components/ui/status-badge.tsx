import type { Capability } from "@vaidya/api-client";

type Status = Capability["status"];

const LABELS: Record<Status, string> = {
  NOT_STARTED: "Not started",
  PLANNED: "Planned",
  SCAFFOLDED: "Interface only",
  IN_PROGRESS: "In progress",
  PARTIAL: "Partly working",
  WORKING: "Working",
  BROKEN: "Broken",
  BLOCKED: "Blocked",
  UNVERIFIED: "Not verified",
  DEFERRED: "Later release",
};

/** Text always carries the meaning; the mark only repeats it. */
export function StatusBadge({ capability }: { capability: Capability | undefined }) {
  if (!capability) return <Mark tone="border-dashed border-control">Status unknown</Mark>;
  if (capability.available) return <Mark tone="border-success bg-success">Available</Mark>;
  const alarming = capability.status === "BROKEN" || capability.status === "BLOCKED";
  // "Working" without availability would mislead, so say what the user can rely on.
  const label = capability.status === "WORKING" ? "Unavailable" : LABELS[capability.status];
  return (
    <Mark tone={alarming ? "border-error-mark bg-error-mark" : "border-control"}>{label}</Mark>
  );
}

function Mark({ tone, children }: { tone: string; children: string }) {
  return (
    <span className="inline-flex items-center gap-2 text-sm whitespace-nowrap text-muted">
      <span className={`size-2.5 rounded-full border-2 ${tone}`} aria-hidden="true" />
      {children}
    </span>
  );
}
