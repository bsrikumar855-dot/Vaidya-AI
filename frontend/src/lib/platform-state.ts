import type { ApiClient, Capabilities, Capability, Readiness } from "@vaidya/api-client";

export type Platform =
  | { reachable: true; capabilities: Capabilities; readiness: Readiness }
  | { reachable: false };

export async function loadPlatform(client: ApiClient, signal?: AbortSignal): Promise<Platform> {
  try {
    const [capabilities, readiness] = await Promise.all([
      client.capabilities({ signal }),
      client.ready({ signal }),
    ]);
    return { reachable: true, capabilities, readiness };
  } catch (error) {
    // Name only: messages can contain internal addresses.
    console.error("platform status unavailable:", error instanceof Error ? error.name : "unknown");
    return { reachable: false };
  }
}

/** Undefined means the status is unknown, which must never be shown as available. */
export function findCapability(platform: Platform, id: string): Capability | undefined {
  return platform.reachable
    ? platform.capabilities.capabilities.find((c) => c.id === id)
    : undefined;
}

export function allAvailable(platform: Platform, ids: readonly string[]): boolean {
  return ids.length > 0 && ids.every((id) => findCapability(platform, id)?.available === true);
}
