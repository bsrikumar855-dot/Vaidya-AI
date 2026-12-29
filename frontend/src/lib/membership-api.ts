import { ApiRequestError } from "@vaidya/api-client";
import { callWorkspaceApi, isObject, parseWorkspaceResponse } from "./workspace-session";

export const ROLES = ["owner", "admin", "clinician_reviewer", "researcher", "viewer"] as const;
export type Role = (typeof ROLES)[number];

export interface Member {
  user_id: string;
  display_name: string;
  roles: Role[];
  status: "ACTIVE" | "INVITED";
}

export interface Invitation {
  id: string;
  workspace_name: string;
  roles: Role[];
}

export interface CaseAccess {
  restricted: boolean;
  user_ids: string[];
}

interface Page<T> {
  items: T[];
  next_cursor: string | null;
}

function isRole(value: unknown): value is Role {
  return ROLES.some((role) => role === value);
}

export function selectedRoles(data: FormData): Role[] {
  return data.getAll("roles").filter(isRole);
}

export function roleLabel(role: string): string {
  return role.replaceAll("_", " ");
}

export function actionError(error: unknown, fallback: string): string {
  if (!(error instanceof ApiRequestError)) return fallback;
  const message = error.body?.message ?? fallback;
  const reference = error.body?.correlation_id;
  return reference ? `${message} Reference ${reference}` : message;
}

function isMember(value: unknown): value is Member {
  return isObject(value) && typeof value.user_id === "string" && typeof value.display_name === "string"
    && Array.isArray(value.roles) && value.roles.every(isRole)
    && (value.status === "ACTIVE" || value.status === "INVITED");
}

function isInvitation(value: unknown): value is Invitation {
  return isObject(value) && typeof value.id === "string" && typeof value.workspace_name === "string"
    && Array.isArray(value.roles) && value.roles.every(isRole);
}

function isCaseAccess(value: unknown): value is CaseAccess {
  return isObject(value) && typeof value.restricted === "boolean" && Array.isArray(value.user_ids)
    && value.user_ids.every((id) => typeof id === "string");
}

function page<T>(item: (value: unknown) => value is T) {
  return (value: unknown): value is Page<T> => isObject(value) && Array.isArray(value.items)
    && value.items.every(item) && (value.next_cursor === null || typeof value.next_cursor === "string");
}

function membersPath(workspace: string): string {
  return `/workspaces/${encodeURIComponent(workspace)}/members`;
}

function pagination(cursor?: string): string {
  return cursor ? `?${new URLSearchParams({ cursor })}` : "";
}

export async function listMembers(workspace: string, cursor?: string, signal?: AbortSignal) {
  const response = await callWorkspaceApi(`${membersPath(workspace)}${pagination(cursor)}`, { signal });
  return parseWorkspaceResponse(response, page(isMember));
}

export async function inviteMember(workspace: string, email: string, roles: Role[], csrf: string, key: string) {
  const response = await callWorkspaceApi(membersPath(workspace), {
    method: "POST",
    headers: { "content-type": "application/json", "x-csrf-token": csrf, "idempotency-key": key },
    body: JSON.stringify({ email, roles }),
  });
  return parseWorkspaceResponse(response, isMember);
}

export async function updateMember(workspace: string, id: string, roles: Role[], csrf: string) {
  const response = await callWorkspaceApi(`${membersPath(workspace)}/${encodeURIComponent(id)}`, {
    method: "PATCH",
    headers: { "content-type": "application/json", "x-csrf-token": csrf },
    body: JSON.stringify({ roles }),
  });
  return parseWorkspaceResponse(response, isMember);
}

export async function removeMember(workspace: string, id: string, csrf: string) {
  await callWorkspaceApi(`${membersPath(workspace)}/${encodeURIComponent(id)}`, {
    method: "DELETE", headers: { "x-csrf-token": csrf },
  });
}

export async function listInvitations(cursor?: string, signal?: AbortSignal) {
  const response = await callWorkspaceApi(`/auth/invitations${pagination(cursor)}`, { signal });
  return parseWorkspaceResponse(response, page(isInvitation));
}

export async function acceptInvitation(id: string, csrf: string) {
  await callWorkspaceApi(`/auth/invitations/${encodeURIComponent(id)}/accept`, {
    method: "POST", headers: { "x-csrf-token": csrf },
  });
}

function accessPath(workspace: string, id: string): string {
  return `/workspaces/${encodeURIComponent(workspace)}/cases/${encodeURIComponent(id)}/access`;
}

async function versionedAccess(response: Response) {
  const etag = response.headers.get("etag");
  if (!etag) throw new ApiRequestError(502, null);
  return { etag, access: await parseWorkspaceResponse(response, isCaseAccess) };
}

export async function getCaseAccess(workspace: string, id: string, signal?: AbortSignal) {
  return versionedAccess(await callWorkspaceApi(accessPath(workspace, id), { signal }));
}

export async function saveCaseAccess(workspace: string, id: string, body: CaseAccess, csrf: string, etag: string) {
  return versionedAccess(await callWorkspaceApi(accessPath(workspace, id), {
    method: "PUT",
    headers: { "content-type": "application/json", "x-csrf-token": csrf, "if-match": etag },
    body: JSON.stringify(body),
  }));
}
