import type { ApiClient, Capability } from "@vaidya/api-client";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CapabilityList } from "@/components/ui/capability-list";
import { PlatformSummary } from "@/components/ui/platform-summary";
import { StatusBadge } from "@/components/ui/status-badge";
import { EvidencePath } from "@/components/visualization/evidence-path";
import { loadPlatform, type Platform } from "@/lib/platform-state";

afterEach(cleanup);

const engine: Capability = {
  id: "E06",
  name: "Medical Imaging Engine",
  kind: "engine",
  status: "SCAFFOLDED",
  available: false,
  release: "V1",
  reason: "No implementation is registered.",
};

const platform = (capabilities: Capability[], ready = true): Platform => ({
  reachable: true,
  readiness: {
    status: ready ? "ready" : "not_ready",
    checks: [{ name: "database", status: ready ? "ok" : "failed", required: true, detail: null }],
  },
  capabilities: {
    service: "test", version: "0", environment: "test", disclaimer: "", contract_version: "1.0.0",
    capabilities,
  },
});

describe("status rendering", () => {
  it("never calls an unavailable capability available", () => {
    render(<StatusBadge capability={{ ...engine, status: "WORKING" }} />);
    expect(screen.queryByText("Available")).toBeNull();
    expect(screen.getByText("Unavailable")).toBeTruthy();
  });

  it("shows the backend's reason", () => {
    render(<CapabilityList platform={platform([engine])} ids={["E06"]} />);
    expect(screen.getByText("Interface only")).toBeTruthy();
    expect(screen.getByText("No implementation is registered.")).toBeTruthy();
  });

  it("shows a capability missing from the report as unknown", () => {
    render(<CapabilityList platform={platform([])} ids={["E06"]} />);
    expect(screen.getByText("Status unknown")).toBeTruthy();
  });

  it("reports failed services", () => {
    render(<PlatformSummary platform={platform([], false)} />);
    expect(screen.getByText("Platform services are not ready")).toBeTruthy();
  });

  it("marks a stage ready only when all its engines are available", () => {
    const partial = [
      { ...engine, id: "E07", available: true },
      { ...engine, id: "E02", available: true },
    ];
    render(<EvidencePath platform={platform(partial)} />);
    expect(screen.getAllByText("Ready")).toHaveLength(1);
  });
});

describe("unreachable backend", () => {
  it("becomes an explicit state instead of an error or a guess", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const fail = () => Promise.reject(new TypeError("fetch failed"));
    const client: ApiClient = { live: fail, ready: fail, capabilities: fail };
    const state = await loadPlatform(client);
    expect(state).toEqual({ reachable: false });

    render(<PlatformSummary platform={state} />);
    expect(screen.getByText("Backend unreachable")).toBeTruthy();
    render(<EvidencePath platform={state} />);
    expect(screen.queryByText("Ready")).toBeNull();
    expect(screen.queryByText("Not available")).toBeNull();
  });
});
