import { ApiRequestError } from "@vaidya/api-client";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";

export const CASE_LINK = "w-fit text-link underline underline-offset-4";
export const SELECT = "min-h-10 rounded-md border border-control bg-surface px-3 py-2 disabled:opacity-60";

export function caseLink(workspace: string, id?: string): string {
  const query = new URLSearchParams({ workspace });
  return id ? `/cases/${encodeURIComponent(id)}?${query}` : `/cases?${query}`;
}

export function caseDocumentsLink(workspace: string, caseId: string, artifact?: string): string {
  const query = new URLSearchParams({ workspace, case: caseId });
  if (artifact) query.set("artifact", artifact);
  return `/documents?${query}`;
}

export function canEditCases(roles: readonly string[]): boolean {
  return roles.some((role) => ["owner", "admin", "clinician_reviewer", "researcher"].includes(role));
}

export function CaseError({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const status = error instanceof ApiRequestError ? error.status : undefined;
  const correlation = error instanceof ApiRequestError ? error.body?.correlation_id : undefined;
  const title = status === 401 ? "Sign in to access cases"
    : status === 403 ? "You do not have permission for this action"
    : status === 404 ? "The requested resource is unavailable"
    : status === 409 ? "This request conflicts with existing data"
    : status === 412 ? "This case has changed"
    : status === 422 ? "Check the submitted values"
    : "The case request could not be completed";
  return (
    <StatePanel state="error" title={title} description={status === 412 ? "Reload the case before saving another change." : undefined}>
      {correlation && <p className="mt-2 break-all text-sm text-muted">Reference {correlation}</p>}
      {status === 401 ? (
        <Link href="/login" className={`mt-2 inline-block ${CASE_LINK}`}>Go to sign in</Link>
      ) : onRetry && (
        <Button variant="secondary" className="mt-3" onClick={onRetry}>
          {status === 412 ? "Reload case" : "Try again"}
        </Button>
      )}
    </StatePanel>
  );
}
