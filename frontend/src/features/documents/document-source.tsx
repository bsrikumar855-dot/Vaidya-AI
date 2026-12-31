"use client";

import { ApiRequestError } from "@vaidya/api-client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { StatePanel } from "@/components/ui/state-panel";
import { caseDocumentsLink, caseLink, CASE_LINK } from "@/features/cases/case-ui";
import { callWorkspaceApi, isObject, parseWorkspaceResponse } from "@/lib/workspace-session";
import { PdfViewer } from "./pdf-viewer";

type Selection = { workspace: string; caseId: string; artifactId: string; initialPage?: number };
type State =
  | { status: "ready"; filename: string }
  | { status: "unavailable" | "error" };

export function DocumentSource({ workspace, caseId, artifactId, initialPage = 1 }: Selection) {
  const [state, setState] = useState<State | null>(null);
  const path = `/workspaces/${encodeURIComponent(workspace)}/artifacts/${encodeURIComponent(artifactId)}`;

  useEffect(() => {
    const abort = new AbortController();
    callWorkspaceApi(path, { signal: abort.signal })
      .then((response) => parseWorkspaceResponse(response, isObject))
      .then((source) => {
        if (abort.signal.aborted) return;
        const { filename } = source;
        const available = typeof filename === "string"
          && source.id === artifactId && source.workspace_id === workspace && source.case_id === caseId
          && source.kind === "CLINICAL_DOCUMENT" && source.media_type === "application/pdf"
          && source.validation_status === "ACCEPTED";
        setState(available ? { status: "ready", filename } : { status: "unavailable" });
      })
      .catch((error: unknown) => {
        if (abort.signal.aborted) return;
        const unavailable = error instanceof ApiRequestError && [401, 403, 404].includes(error.status);
        setState({ status: unavailable ? "unavailable" : "error" });
      });
    return () => abort.abort();
  }, [path, workspace, caseId, artifactId]);

  return (
    <div className="grid min-w-0 gap-4">
      <nav aria-label="Document navigation" className="flex flex-wrap gap-4">
        <Link href={caseLink(workspace, caseId)} className={CASE_LINK}>Back to case</Link>
        <Link href={caseDocumentsLink(workspace, caseId)} className={CASE_LINK}>Case documents</Link>
      </nav>
      {!state && <StatePanel state="loading" title="Loading document source" />}
      {state?.status === "unavailable" && <StatePanel state="unavailable" title="Document source unavailable" />}
      {state?.status === "error" && <StatePanel state="error" title="Document source could not be loaded" />}
      {state?.status === "ready" && (
        <>
          <section aria-labelledby="source-document" className="grid min-w-0 gap-3 border border-line bg-surface px-5 py-4">
            <h2 id="source-document" className="font-semibold">Source document</h2>
            <p className="break-all">{state.filename}</p>
            <a href={`/api/v1${path}/content`} className={`w-fit ${CASE_LINK}`} download={state.filename}>Download PDF</a>
            <PdfViewer key={initialPage} contentPath={`${path}/content`} initialPage={initialPage} />
          </section>
          <StatePanel state="unavailable" title="Document analysis unavailable" />
        </>
      )}
    </div>
  );
}
