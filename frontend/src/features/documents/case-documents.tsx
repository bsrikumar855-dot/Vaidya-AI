"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { ClinicalCase } from "@vaidya/shared-contracts";
import { StatePanel } from "@/components/ui/state-panel";
import { CasePdfArtifacts } from "@/features/cases/case-artifacts";
import { canEditCases, CaseError, caseLink, CASE_LINK } from "@/features/cases/case-ui";
import { readCase } from "@/lib/cases-api";
import { loadSession } from "@/lib/workspace-session";

type CaseState =
  | { status: "loading" | "unavailable" }
  | { status: "error"; error: unknown }
  | { status: "ready"; record: ClinicalCase; csrf: string; canUpload: boolean };

export function CaseDocuments({ workspace, caseId }: { workspace: string; caseId: string }) {
  const [state, setState] = useState<CaseState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();

    async function loadCase() {
      const session = await loadSession(abort.signal);
      const { data: record } = await readCase(workspace, caseId, abort.signal);
      if (abort.signal.aborted) return;
      if (record.id !== caseId || record.workspace_id !== workspace) {
        setState({ status: "unavailable" });
        return;
      }
      const roles = session.memberships.find((membership) => membership.workspace_id === workspace)?.roles ?? [];
      setState({
        status: "ready", record, csrf: session.csrf_token,
        canUpload: record.status !== "ARCHIVED" && canEditCases(roles),
      });
    }

    void loadCase().catch((error: unknown) => {
      if (!abort.signal.aborted) setState({ status: "error", error });
    });
    return () => abort.abort();
  }, [workspace, caseId, attempt]);

  return (
    <div className="grid gap-4">
      <Link href={caseLink(workspace, caseId)} className={CASE_LINK}>Back to case</Link>
      {state.status === "loading" && <StatePanel state="loading" title="Loading case documents" />}
      {state.status === "unavailable" && <StatePanel state="unavailable" title="Case documents unavailable" />}
      {state.status === "error" && <CaseError error={state.error} onRetry={() => {
        setState({ status: "loading" });
        setAttempt((previous) => previous + 1);
      }} />}
      {state.status === "ready" && (
        <section aria-labelledby="case-documents">
          <h2 id="case-documents" className="break-words text-xl font-semibold">{state.record.title}</h2>
          <CasePdfArtifacts workspace={workspace} caseId={caseId} csrf={state.csrf}
            classification={state.record.data_classification} canUpload={state.canUpload} />
        </section>
      )}
    </div>
  );
}
