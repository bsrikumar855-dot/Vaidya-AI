import { ApiRequestError } from "@vaidya/api-client";
import type { ClinicalCase } from "@vaidya/shared-contracts";
import { callWorkspaceApi, isObject, parseWorkspaceResponse } from "./workspace-session";

export type NewCase = Pick<ClinicalCase, "title" | "subject_pseudonym" | "data_classification">;
export type CaseUpdate = Partial<Pick<ClinicalCase, "title">> & { status?: "OPEN" | "CLOSED" };

export interface CasePage {
  items: ClinicalCase[];
  next_cursor: string | null;
}

export interface VersionedCase {
  data: ClinicalCase;
  etag: string;
}

function isCase(value: unknown): value is ClinicalCase {
  return isObject(value) && typeof value.id === "string" && typeof value.workspace_id === "string"
    && typeof value.title === "string" && typeof value.subject_pseudonym === "string"
    && typeof value.updated_at === "string" && typeof value.version === "number"
    && (value.status === "OPEN" || value.status === "CLOSED" || value.status === "ARCHIVED")
    && (value.data_classification === "SYNTHETIC" || value.data_classification === "DEIDENTIFIED");
}

function isCasePage(value: unknown): value is CasePage {
  return isObject(value) && Array.isArray(value.items) && value.items.every(isCase)
    && (value.next_cursor === null || typeof value.next_cursor === "string");
}

function path(workspace: string, id?: string): string {
  const root = `/workspaces/${encodeURIComponent(workspace)}/cases`;
  return id ? `${root}/${encodeURIComponent(id)}` : root;
}

async function versioned(response: Response): Promise<VersionedCase> {
  const etag = response.headers.get("etag");
  if (!etag) throw new ApiRequestError(502, null);
  return { etag, data: await parseWorkspaceResponse(response, isCase) };
}

export type CaseFilters = { search: string; status: "current" | "all" | ClinicalCase["status"] };
export const DEFAULT_CASE_FILTERS: CaseFilters = { search: "", status: "current" };

export async function listCases(
  workspace: string, filters = DEFAULT_CASE_FILTERS, cursor?: string, signal?: AbortSignal,
): Promise<CasePage> {
  const query = new URLSearchParams({ include_archived: String(filters.status === "all") });
  if (filters.search) query.set("q", filters.search);
  if (filters.status !== "all" && filters.status !== "current") query.set("status", filters.status);
  if (cursor) query.set("cursor", cursor);
  return parseWorkspaceResponse(await callWorkspaceApi(`${path(workspace)}?${query}`, { signal }), isCasePage);
}

export async function createCase(workspace: string, input: NewCase, csrf: string, key: string): Promise<ClinicalCase> {
  return parseWorkspaceResponse(await callWorkspaceApi(path(workspace), {
    method: "POST",
    headers: { "content-type": "application/json", "x-csrf-token": csrf, "idempotency-key": key },
    body: JSON.stringify(input),
  }), isCase);
}

export async function readCase(workspace: string, id: string, signal?: AbortSignal): Promise<VersionedCase> {
  return versioned(await callWorkspaceApi(path(workspace, id), { signal }));
}

export async function updateCase(
  workspace: string,
  id: string,
  input: CaseUpdate,
  csrf: string,
  etag: string,
): Promise<VersionedCase> {
  return versioned(await callWorkspaceApi(path(workspace, id), {
    method: "PATCH",
    headers: { "content-type": "application/json", "x-csrf-token": csrf, "if-match": etag },
    body: JSON.stringify(input),
  }));
}

export async function archiveCase(workspace: string, id: string, csrf: string, etag: string): Promise<VersionedCase> {
  return versioned(await callWorkspaceApi(`${path(workspace, id)}/archive`, {
    method: "POST",
    headers: { "x-csrf-token": csrf, "if-match": etag },
  }));
}

export async function restoreCase(workspace: string, id: string, csrf: string, etag: string): Promise<VersionedCase> {
  return versioned(await callWorkspaceApi(`${path(workspace, id)}/restore`, {
    method: "POST",
    headers: { "x-csrf-token": csrf, "if-match": etag },
  }));
}
