import { findCapability, type Platform } from "@/lib/platform-state";
import { StatusBadge } from "./status-badge";

export function CapabilityList({ platform, ids }: { platform: Platform; ids: readonly string[] }) {
  return (
    <ul className="divide-y divide-line border-y border-line">
      {ids.map((id) => {
        const capability = findCapability(platform, id);
        return (
          <li key={id} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[1fr_auto]">
            <span className="font-medium">
              {capability?.name ?? "Unnamed capability"}{" "}
              <span className="font-normal text-muted">{id}</span>
            </span>
            <StatusBadge capability={capability} />
            {capability?.reason && !capability.available && (
              <span className="max-w-prose text-sm text-muted">{capability.reason}</span>
            )}
          </li>
        );
      })}
    </ul>
  );
}
