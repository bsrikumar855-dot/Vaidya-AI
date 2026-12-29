const API_PREFIX = "/api/v1";
const AUTH_LOGIN = `${API_PREFIX}/auth/login`;
const AUTH_CALLBACK = `${API_PREFIX}/auth/callback`;
const AUTH_SESSION = `${API_PREFIX}/auth/session`;
const WORKSPACES = `${API_PREFIX}/workspaces`;

const ROUTES: ReadonlyMap<string, readonly string[]> = new Map([
  [AUTH_LOGIN, ["GET"]],
  [AUTH_CALLBACK, ["GET"]],
  [AUTH_SESSION, ["GET", "DELETE"]],
  [`${API_PREFIX}/auth/invitations`, ["GET"]],
  [WORKSPACES, ["GET", "POST"]],
]);
const AUTH_COOKIES = new Set(["vaidya_session", "vaidya_oidc_state"]);
const REQUEST_HEADERS = ["content-type", "idempotency-key", "if-match", "x-csrf-token", "x-correlation-id"];
const RESPONSE_HEADERS = ["content-type", "etag", "location", "retry-after", "x-correlation-id"];
const MAX_REQUEST_BYTES = 4096;
const ID_PATTERN = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}";
const SCOPED_ROUTES = [
  { path: new RegExp(`^${API_PREFIX}/auth/invitations/${ID_PATTERN}/accept$`, "i"), methods: ["POST"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/members$`, "i"), methods: ["GET", "POST"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/members/${ID_PATTERN}$`, "i"), methods: ["PATCH", "DELETE"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/cases$`, "i"), methods: ["GET", "POST"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/cases/${ID_PATTERN}/access$`, "i"), methods: ["GET", "PUT"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/cases/${ID_PATTERN}$`, "i"), methods: ["GET", "PATCH"] },
  { path: new RegExp(`^${WORKSPACES}/${ID_PATTERN}/cases/${ID_PATTERN}/archive$`, "i"), methods: ["POST"] },
];

class PayloadTooLarge extends Error {}

export function correlationReference(value: string | null): string | null {
  const uuid = new RegExp(`^${ID_PATTERN}$`, "i");
  return value && uuid.test(value) ? value : null;
}

function loginError(status: number, headers: Headers): Response {
  const query = new URLSearchParams({ error: status >= 500 ? "unavailable" : "sign-in" });
  const reference = correlationReference(headers.get("x-correlation-id"));
  if (reference) query.set("reference", reference);
  headers.set("location", `/login?${query}`);
  headers.delete("content-type");
  return new Response(null, { status: 303, headers });
}

async function readRequestBody(request: Request): Promise<string> {
  if (!request.body) return "";
  const reader = request.body.getReader();
  const decoder = new TextDecoder();
  let bytes = 0;
  let value = "";
  try {
    for (let chunk = await reader.read(); !chunk.done; chunk = await reader.read()) {
      bytes += chunk.value.byteLength;
      if (bytes > MAX_REQUEST_BYTES) {
        await reader.cancel();
        throw new PayloadTooLarge();
      }
      value += decoder.decode(chunk.value, { stream: true });
    }
    return value + decoder.decode();
  } finally {
    reader.releaseLock();
  }
}

/** Keep the browser on one origin while proxying only the current platform entry points. */
export async function forwardAuthRequest(request: Request): Promise<Response> {
  const { pathname, search } = new URL(request.url);
  const methods = ROUTES.get(pathname)
    ?? SCOPED_ROUTES.find((route) => route.path.test(pathname))?.methods;
  if (!methods?.includes(request.method)) {
    return new Response(null, { status: 404 });
  }

  const redirects = pathname === AUTH_LOGIN || pathname === AUTH_CALLBACK;
  const base = process.env.BACKEND_INTERNAL_URL ?? "http://localhost:8000";
  const headers = new Headers({ accept: "application/json" });
  for (const name of REQUEST_HEADERS) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const cookies = (request.headers.get("cookie") ?? "")
    .split(";")
    .map((value) => value.trim())
    .filter((value) => AUTH_COOKIES.has(value.slice(0, value.indexOf("="))));
  if (cookies.length) headers.set("cookie", cookies.join("; "));

  try {
    const body = request.body ? await readRequestBody(request) : undefined;
    const response = await fetch(`${base.replace(/\/+$/, "")}${pathname}${search}`, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      redirect: "manual",
      signal: AbortSignal.timeout(15_000),
    });
    const forwarded = new Headers({ "cache-control": "no-store", "referrer-policy": "no-referrer" });
    for (const name of RESPONSE_HEADERS) {
      const value = response.headers.get(name);
      if (value) forwarded.set(name, value);
    }
    for (const cookie of response.headers.getSetCookie()) {
      if (AUTH_COOKIES.has(cookie.slice(0, cookie.indexOf("=")))) {
        forwarded.append("set-cookie", cookie);
      }
    }
    if (redirects && (response.status !== 303 || !forwarded.has("location"))) {
      await response.body?.cancel();
      return loginError(response.status, forwarded);
    }
    return new Response(response.body, { status: response.status, headers: forwarded });
  } catch (error) {
    const correlationId = crypto.randomUUID();
    const errorHeaders = new Headers({
      "cache-control": "no-store",
      "referrer-policy": "no-referrer",
      "x-correlation-id": correlationId,
    });
    if (redirects) return loginError(503, errorHeaders);
    const oversized = error instanceof PayloadTooLarge;
    return Response.json(
      {
        error: {
          code: oversized ? "PAYLOAD_TOO_LARGE" : "DEPENDENCY_UNAVAILABLE",
          message: oversized ? "The request is too large." : "The platform API is unavailable.",
          correlation_id: correlationId,
          details: {},
        },
      },
      { status: oversized ? 413 : 503, headers: errorHeaders },
    );
  }
}
