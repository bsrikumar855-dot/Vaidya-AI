import type { ExecutionMode, Limitation, Provenance, ReviewStatus, Uuid } from "@vaidya/shared-contracts";
import type { ReactNode } from "react";

const EXECUTION_LABELS: Record<ExecutionMode, string> = {
  LIVE: "Live execution",
  FIXTURE: "Test fixture, not medical inference",
  UNAVAILABLE: "Execution unavailable",
};

const REVIEW_LABELS: Record<ReviewStatus, string> = {
  UNREVIEWED: "Unreviewed",
  IN_REVIEW: "In review",
  APPROVED: "Approved by reviewer",
  REJECTED: "Rejected by reviewer",
  CORRECTION_REQUESTED: "Correction requested",
};

export function FindingProvenance({
  executionMode,
  reviewStatus,
  provenance,
  limitations,
  renderSource,
}: {
  executionMode: ExecutionMode;
  reviewStatus: ReviewStatus;
  provenance: Provenance;
  limitations: readonly Limitation[];
  renderSource: (artifactId: Uuid) => ReactNode;
}) {
  const artifacts = provenance.source_artifact_ids;
  return (
    <dl className="grid gap-3 break-words rounded-md border border-line bg-surface p-4 text-sm">
      <div>
        <dt className="font-semibold">Execution</dt>
        <dd>{EXECUTION_LABELS[executionMode]}</dd>
      </div>
      <div>
        <dt className="font-semibold">Review status</dt>
        <dd>{executionMode === "LIVE" ? REVIEW_LABELS[reviewStatus] : "Review approval unavailable"}</dd>
      </div>
      <div>
        <dt className="font-semibold">Producer</dt>
        <dd>{provenance.produced_by} · {provenance.producer_version}</dd>
        {provenance.notes && <dd className="text-muted">{provenance.notes}</dd>}
      </div>
      <div>
        <dt className="font-semibold">Source artifacts</dt>
        <dd>
          {artifacts.length === 0 ? "No source artifacts recorded" : (
            <ul className="mt-1 list-disc space-y-1 pl-5">
              {artifacts.map((artifactId) => <li key={artifactId}>{renderSource(artifactId)}</li>)}
            </ul>
          )}
        </dd>
      </div>
      <div>
        <dt className="font-semibold">Limitations</dt>
        <dd>
          {limitations.length === 0 ? "No limitations recorded" : (
            <ul className="mt-1 list-disc space-y-1 pl-5 text-warning">
              {limitations.map(({ code, message }) => <li key={`${code}:${message}`}>{message}</li>)}
            </ul>
          )}
        </dd>
      </div>
    </dl>
  );
}
