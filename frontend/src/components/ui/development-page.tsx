import type { Metadata } from "next";
import type { ReactNode } from "react";
import { EvidencePath } from "@/components/visualization/evidence-path";
import { getPlatform } from "@/lib/platform";
import { getRoute, type RoutePath } from "@/lib/routes";
import { CapabilityList } from "./capability-list";
import { PlatformSummary } from "./platform-summary";

export function routeMetadata(path: RoutePath): Metadata {
  const { title, purpose } = getRoute(path);
  return { title, description: purpose };
}

/** Stands in for a page that has not been built. Shows real platform status, never sample data. */
export async function DevelopmentPage({
  path,
  children,
}: {
  path: RoutePath;
  children?: ReactNode;
}) {
  const route = getRoute(path);
  const platform = await getPlatform();
  const needs = [...route.modules, ...route.engines];
  return (
    <div className="max-w-6xl">
      <h1 className="text-3xl font-semibold tracking-tight">{route.title}</h1>
      <p className="mt-3 max-w-prose text-lg text-muted">{route.purpose}</p>

      <p className="mt-6 inline-block rounded-md bg-raised px-3 py-1.5 text-sm font-medium">
        Not built yet. Nothing on this page is clinical data.
      </p>

      <div className="mt-6">
        <PlatformSummary platform={platform} />
      </div>
      {children}

      <div className="mt-10 grid gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <section aria-labelledby="needs">
          <h2 id="needs" className="mb-3 text-xl font-semibold tracking-tight">
            What this page needs
          </h2>
          <CapabilityList platform={platform} ids={needs} />
          <p className="mt-4 text-sm text-muted">
            Requirements: {route.requirements.join(", ")}
          </p>
        </section>
        {route.engines.length > 0 && (
          <section aria-labelledby="path">
            <h2 id="path" className="mb-4 text-xl font-semibold tracking-tight">
              Where it sits in the evidence path
            </h2>
            <EvidencePath platform={platform} highlight={needs} />
          </section>
        )}
      </div>
    </div>
  );
}
