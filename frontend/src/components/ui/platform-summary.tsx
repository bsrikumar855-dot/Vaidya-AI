import type { ReadinessCheck } from "@vaidya/api-client";
import type { Platform } from "@/lib/platform-state";
import { StatePanel } from "./state-panel";

const CHECK_LABELS: Record<ReadinessCheck["status"], string> = {
  ok: "Connected",
  failed: "Failed",
  not_configured: "Not configured",
};

/** What the backend says about itself, or that it said nothing. */
export function PlatformSummary({ platform }: { platform: Platform }) {
  if (!platform.reachable) {
    return (
      <StatePanel
        state="unavailable"
        title="Backend unreachable"
        description="Capability status is unknown. Reload this page to check again."
      />
    );
  }
  const { readiness } = platform;
  const ready = readiness.status === "ready";
  return (
    <StatePanel
      state={ready ? "ready" : "unavailable"}
      title={ready ? "Platform services are ready" : "Platform services are not ready"}
    >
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
    </StatePanel>
  );
}
