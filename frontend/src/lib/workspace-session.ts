import { ApiRequestError, type ApiErrorBody } from "@vaidya/api-client";

export interface WorkspaceSession {
  user_id: string;
  display_name: string;
  expires_at: string;
  csrf_token: string;
  memberships: { workspace_id: string; roles: string[] }[];
}

export interface WorkspaceSummary {
  id: string;
  name: string;
  my_roles: string[];
}

export interface WorkspacePage {
  items: WorkspaceSummary[];
  next_cursor: string | null;
}

export function isObject(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function isSession(value: unknown): value is WorkspaceSession {
  return isObject(value) && typeof value.user_id === "string"
    && typeof value.display_name === "string" && typeof value.expires_at === "string"
    && typeof value.csrf_token === "string" && value.csrf_token.length > 0
    && Array.isArray(value.memberships) && value.memberships.every((member) => isObject(member)
      && typeof member.workspace_id === "string" && Array.isArray(member.roles)
      && member.roles.every((role) => typeof role === "string"));
}

function isWorkspace(value: unknown): value is WorkspaceSummary {
  return isObject(value) && typeof value.id === "string" && typeof value.name === "string"
    && Array.isArray(value.my_roles) && value.my_roles.every((role) => typeof role === "string");
}

function isWorkspacePage(value: unknown): value is WorkspacePage {
  return isObject(value) && Array.isArray(value.items) && value.items.every(isWorkspace)
    && (value.next_cursor === null || typeof value.next_cursor === "string");
}

export async function callWorkspaceApi(path: string, init?: RequestInit): Promise<Response> {
  const response = await fetch(`/api/v1${path}`, {
    credentials: "same-origin",
    cache: "no-store",
    ...init,
  });
  if (response.ok) return response;
  const body: unknown = await response.json().catch(() => null);
  const error = isObject(body) && isObject(body.error)
    && typeof body.error.message === "string" && typeof body.error.code === "string"
    && typeof body.error.correlation_id === "string"
    ? body.error as ApiErrorBody["error"] : null;
  throw new ApiRequestError(response.status, error);
}

export async function parseWorkspaceResponse<T>(
  response: Response,
  valid: (body: unknown) => body is T,
): Promise<T> {
  const body: unknown = await response.json().catch(() => null);
  if (valid(body)) return body;
  throw new ApiRequestError(502, null);
}

export async function loadSession(signal: AbortSignal): Promise<WorkspaceSession> {
  return parseWorkspaceResponse(await callWorkspaceApi("/auth/session", { signal }), isSession);
}

export async function listWorkspaces(cursor?: string, signal?: AbortSignal): Promise<WorkspacePage> {
  const query = cursor ? `?${new URLSearchParams({ cursor })}` : "";
  return parseWorkspaceResponse(await callWorkspaceApi(`/workspaces${query}`, { signal }), isWorkspacePage);
}

export async function createWorkspace(
  name: string,
  csrf: string,
  idempotencyKey: string,
): Promise<WorkspaceSummary> {
  return parseWorkspaceResponse(await callWorkspaceApi("/workspaces", {
    method: "POST",
    headers: { "content-type": "application/json", "x-csrf-token": csrf, "idempotency-key": idempotencyKey },
    body: JSON.stringify({ name }),
  }), isWorkspace);
}

export async function endSession(csrf: string): Promise<void> {
  await callWorkspaceApi("/auth/session", { method: "DELETE", headers: { "x-csrf-token": csrf } });
}
