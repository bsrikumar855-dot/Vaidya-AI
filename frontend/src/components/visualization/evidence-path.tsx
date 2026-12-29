import type { CSSProperties } from "react";
import { EVIDENCE_PATH } from "@/lib/evidence-path";
import { allAvailable, type Platform } from "@/lib/platform-state";

interface Props {
  platform: Platform;
  /** Engines and modules used by the current page; stages that involve them are emphasised. */
  highlight?: readonly string[];
  animate?: boolean;
}

/** The route every finding must take. A hollow stage cannot run yet; a filled one can. */
export function EvidencePath({ platform, highlight, animate = false }: Props) {
  return (
    <ol className={animate ? "draw-path" : undefined}>
      {EVIDENCE_PATH.map((stage, i) => {
        const ready = allAvailable(platform, stage.module ? [stage.module] : stage.parts);
        const emphasised = !highlight || [...stage.parts, stage.module ?? ""].some((p) => highlight.includes(p));
        const last = i === EVIDENCE_PATH.length - 1;
        const state = !platform.reachable ? "Unknown" : ready ? "Ready" : "Not available";
        return (
          <li
            key={stage.name}
            style={{ "--i": i } as CSSProperties}
            className="relative flex items-baseline gap-4 pb-4 pl-8 last:pb-0"
          >
            {!last && (
              <span
                aria-hidden="true"
                className={`absolute top-4 bottom-[-0.35rem] left-[0.4375rem] border-l-2 ${ready ? "border-accent" : "border-dashed border-line"}`}
              />
            )}
            <span
              aria-hidden="true"
              className={`absolute top-1 left-0 size-4 rounded-full border-2 ${
                ready
                  ? "border-accent bg-accent"
                  : emphasised
                    ? "border-link bg-canvas"
                    : "border-line bg-canvas"
              }`}
            />
            <span className={emphasised ? "font-medium text-ink" : "text-muted"}>{stage.name}</span>
            <span className="ml-auto text-sm text-muted">{state}</span>
          </li>
        );
      })}
    </ol>
  );
}
