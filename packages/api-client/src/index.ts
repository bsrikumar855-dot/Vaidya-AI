import type { ErrorCode, ImplementationStatus } from "@vaidya/shared-contracts";

export { createPlatformClient, type PlatformPaths } from "./platform";

export interface Liveness {
  status: "ok";
}

export interface ReadinessCheck {
  name: string;
  status: "ok" | "failed" | "not_configured";
  required: boolean;
  detail: string | null;
}

export interface Readiness {
  status: "ready" | "not_ready";
  checks: ReadinessCheck[];
}

export interface Capability {
  id: string;
  name: string;
  kind: "module" | "engine" | "agent" | "model";
  status: ImplementationStatus;
  available: boolean;
  release: string;
  reason: string | null;
}

export interface Capabilities {
  service: string;
  version: string;
  environment: string;
  disclaimer: string;
  contract_version: string;
  capabilities: Capability[];
}

export interface ApiErrorBody {
  error: {
    code: ErrorCode;
    message: string;
    correlation_id: string;
    details: Record<string, string | number | boolean | null>;
  };
}

/** The API answered with an error, or with something that is not the documented shape. */
export class ApiRequestError extends Error {
  constructor(
    readonly status: number,
    /** Null when the response body was not an ApiError, for example from a proxy. */
    readonly body: ApiErrorBody["error"] | null,
  ) {
    super(body ? `${body.code}: ${body.message}` : `Unexpected response with HTTP ${status}`);
    this.name = "ApiRequestError";
  }
}

export interface RequestOptions {
  signal?: AbortSignal;
}

export interface ApiClientOptions {
  /** Origin of the backend, without /api/v1. */
  baseUrl: string;
  fetch?: typeof globalThis.fetch;
}

export interface ApiClient {
  live(options?: RequestOptions): Promise<Liveness>;
  /** Resolves for HTTP 200 and 503: "not_ready" is an answer, not a transport failure. */
  ready(options?: RequestOptions): Promise<Readiness>;
  capabilities(options?: RequestOptions): Promise<Capabilities>;
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null;

export function createApiClient({ baseUrl, fetch = globalThis.fetch }: ApiClientOptions): ApiClient {
  const root = `${baseUrl.replace(/\/+$/, "")}/api/v1`;

  async function get<T>(
    path: string,
    isExpected: (body: Record<string, unknown>) => boolean,
    { signal }: RequestOptions = {},
    accepted: readonly number[] = [200],
  ): Promise<T> {
    const response = await fetch(`${root}${path}`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });
    const text = await response.text();
    let body: unknown = null;
    try {
      body = JSON.parse(text);
    } catch {
      // Not JSON; reported below with the HTTP status.
    }
    if (accepted.includes(response.status) && isObject(body) && isExpected(body)) return body as T;
    const error = isObject(body) && isObject(body.error) ? body.error : null;
    throw new ApiRequestError(response.status, error as ApiErrorBody["error"] | null);
  }

  return {
    live: (options) => get("/health/live", (b) => b.status === "ok", options),
    ready: (options) => get("/health/ready", (b) => Array.isArray(b.checks), options, [200, 503]),
    capabilities: (options) => get("/capabilities", (b) => Array.isArray(b.capabilities), options),
  };
}
