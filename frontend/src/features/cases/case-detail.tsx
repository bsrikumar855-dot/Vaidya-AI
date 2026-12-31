"use client";

import Link from "next/link";
import { useEffect, useId, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { TextField } from "@/components/ui/text-field";
import { CaseAccessEditor } from "@/features/access/case-access-editor";
import { archiveCase, readCase, restoreCase, updateCase, type CaseUpdate, type VersionedCase } from "@/lib/cases-api";
import { loadSession } from "@/lib/workspace-session";
import { CaseArtifacts } from "./case-artifacts";
import { BACKUP_NOTICE, CaseRetention } from "./case-retention";
import { canEditCases, CaseError, caseDocumentsLink, caseLink, CASE_LINK, SELECT } from "./case-ui";

type Detail =
  | { state: "loading" }
  | { state: "erasure"; csrf: string; owner: boolean }
  | { state: "error"; error: unknown }
  | { state: "ready"; record: VersionedCase; roles: string[]; csrf: string };

export function CaseDetail({ id, workspace }: { id: string; workspace: string }) {
  const statusId = useId();
  const [detail, setDetail] = useState<Detail>({ state: "loading" });
  const [revision, setRevision] = useState(0);
  const [action, setAction] = useState<"save" | "archive" | "restore" | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState<{ value: unknown } | null>(null);

  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const session = await loadSession(abort.signal);
        const record = await readCase(workspace, id, abort.signal);
        const roles = session.memberships.find((entry) => entry.workspace_id === workspace)?.roles ?? [];
        if (!abort.signal.aborted) setDetail({ state: "ready", record, roles, csrf: session.csrf_token });
      } catch (failure) {
        if (!abort.signal.aborted) setDetail({ state: "error", error: failure });
      }
    }
    void load();
    return () => abort.abort();
  }, [id, revision, workspace]);

  function refresh() {
    setNotice("");
    setError(null);
    setDetail({ state: "loading" });
    setRevision((value) => value + 1);
  }

  if (detail.state === "loading") return <StatePanel state="loading" title="Loading case" />;
  if (detail.state === "error") return <CaseError error={detail.error} onRetry={refresh} />;
  if (detail.state === "erasure") return (
    <div className="grid max-w-3xl gap-4">
      <p role="status">Case erasure requested. {BACKUP_NOTICE}</p>
      <Link href={caseLink(workspace)} className={CASE_LINK}>Back to cases</Link>
      {detail.owner && <CaseRetention workspace={workspace} caseId={id} csrf={detail.csrf}
        owner pending onErasure={() => undefined} />}
    </div>
  );

  const { record, roles, csrf } = detail;
  const { data, etag } = record;
  const disabled = action !== null;
  const canManageRetention = roles.includes("owner") || roles.includes("admin");

  async function applyMutation(kind: "save" | "archive" | "restore", mutation: () => Promise<VersionedCase>) {
    if (disabled) return;
    setAction(kind);
    setNotice("");
    setError(null);
    try {
      setDetail({ state: "ready", roles, csrf, record: await mutation() });
      setNotice({ save: "Changes saved.", archive: "Case archived.", restore: "Case restored as open." }[kind]);
    } catch (failure) {
      setError({ value: failure });
    } finally {
      setAction(null);
    }
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (data.status === "ARCHIVED") return;
    const values = new FormData(event.currentTarget);
    const title = String(values.get("title") ?? "").trim();
    const status = values.get("status");
    if (!title || (status !== "OPEN" && status !== "CLOSED")) {
      setNotice("Enter a title and select a status.");
      return;
    }
    const input: CaseUpdate = {};
    if (title !== data.title) input.title = title;
    if (status !== data.status) input.status = status;
    if (!Object.keys(input).length) {
      setNotice("There are no changes to save.");
      return;
    }
    void applyMutation("save", () => updateCase(workspace, id, input, csrf, etag));
  }

  return (
    <div className="grid max-w-3xl gap-6">
      <Link href={caseLink(workspace)} className={CASE_LINK}>Back to cases</Link>
      <div className="grid gap-3">
        <h2 className="break-words text-2xl font-semibold">{data.title}</h2>
        <dl className="grid gap-4 border-y border-line py-4 sm:grid-cols-3">
          <div><dt className="text-sm text-muted">Subject pseudonym</dt><dd className="break-all">{data.subject_pseudonym}</dd></div>
          <div><dt className="text-sm text-muted">Data classification</dt><dd>{data.data_classification === "SYNTHETIC" ? "Synthetic" : "De-identified"}</dd></div>
          <div><dt className="text-sm text-muted">Case status</dt><dd>{data.status.toLowerCase()}</dd></div>
        </dl>
      </div>
      {notice && <p role="status">{notice}</p>}
      {error && <CaseError error={error.value} onRetry={refresh} />}
      {canEditCases(roles) && data.status !== "ARCHIVED" && (
        <form key={data.version} className="grid max-w-lg gap-4" onSubmit={save}>
          <h3 className="text-xl font-semibold">Edit case</h3>
          <TextField label="Case title" name="title" defaultValue={data.title} maxLength={200} required disabled={disabled} />
          <div className="grid gap-1.5">
            <label htmlFor={statusId} className="font-medium">Status</label>
            <select id={statusId} className={SELECT} name="status" defaultValue={data.status} disabled={disabled}>
              <option value="OPEN">Open</option><option value="CLOSED">Closed</option>
            </select>
          </div>
          <Button type="submit" className="w-fit" disabled={disabled}>{action === "save" ? "Saving…" : "Save changes"}</Button>
        </form>
      )}
      {data.status !== "ARCHIVED" && roles.some((role) => ["owner", "admin", "researcher"].includes(role)) && (
        <details className="border-t border-line pt-4">
          <summary className="w-fit cursor-pointer font-medium">Archive case</summary>
          <p className="mt-2 text-muted">Archived cases appear when the archived status is selected in the case list.</p>
          <Button
            variant="secondary"
            className="mt-3"
            disabled={disabled}
            onClick={() => void applyMutation("archive", () => archiveCase(workspace, id, csrf, etag))}
          >
            {action === "archive" ? "Archiving…" : "Confirm archive"}
          </Button>
        </details>
      )}
      {roles.some((role) => ["owner", "admin", "researcher"].includes(role)) && (
        <CaseAccessEditor workspace={workspace} id={id} csrf={csrf} disabled={disabled} onVersion={(next) => {
          setDetail((current) => current.state === "ready"
            ? { ...current, record: { ...current.record, etag: next } } : current);
        }} />
      )}
      {data.status === "ARCHIVED" && roles.some((role) => ["owner", "admin", "researcher"].includes(role)) && (
        <details className="border-t border-line pt-4">
          <summary className="w-fit cursor-pointer font-medium">Restore case</summary>
          <p className="mt-2 text-muted">The case returns to the active list with its existing access restrictions.</p>
          <Button variant="secondary" className="mt-3" disabled={disabled}
            onClick={() => void applyMutation("restore", () => restoreCase(workspace, id, csrf, etag))}>
            {action === "restore" ? "Restoring…" : "Restore as open"}
          </Button>
        </details>
      )}
      <CaseArtifacts workspace={workspace} caseId={id} csrf={csrf} classification={data.data_classification}
        canUpload={canEditCases(roles) && data.status !== "ARCHIVED"} canErase={canManageRetention} />
      <Link href={caseDocumentsLink(workspace, id)} className={CASE_LINK}>Open Document Studio</Link>
      {canManageRetention && <CaseRetention key={id} workspace={workspace} caseId={id} csrf={csrf}
        owner={roles.includes("owner")} onErasure={() => setDetail({ state: "erasure", csrf, owner: roles.includes("owner") })} />}
      <StatePanel state="unavailable" title="Case analysis is unavailable" />
    </div>
  );
}
