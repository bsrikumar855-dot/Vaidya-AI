import type { ReadinessCheck } from "@vaidya/api-client";
import type { Platform } from "@/lib/platform-state";

const CHECK_LABELS: Record<ReadinessCheck["status"], string> = {
  ok: "Connected",
  failed: "Failed",
  not_configured: "Not configured",
};

/** What the backend says about itself, or that it said nothing. */
export function PlatformSummary({ platform }: { platform: Platform }) {
  if (!platform.reachable) {
    return (
      <div role="status" className="border-l-4 border-error-mark bg-surface px-5 py-4">
        <p className="font-semibold">Backend unreachable</p>
        <p className="mt-1 max-w-prose text-muted">
          The platform API did not answer, so the status of every capability is unknown. Start it
          with <code className="font-mono text-sm text-ink">make dev</code>, then reload this page.
        </p>
      </div>
    );
  }
  const { readiness } = platform;
  const ready = readiness.status === "ready";
  return (
    <div
      role="status"
      className={`border-l-4 bg-surface px-5 py-4 ${ready ? "border-success" : "border-error-mark"}`}
    >
      <p className="font-semibold">
        {ready ? "Platform services are ready" : "Platform services are not ready"}
      </p>
      <dl className="mt-2 flex flex-wrap gap-x-8 gap-y-2 text-sm">
        {readiness.checks.map((check) => (
          <div key={check.name} className="flex gap-2">
            <dt className="text-muted">{check.name}</dt>
            <dd className={check.status === "failed" ? "text-error" : undefined}>
              {CHECK_LABELS[check.status]}
              {!check.required && " (optional)"}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
