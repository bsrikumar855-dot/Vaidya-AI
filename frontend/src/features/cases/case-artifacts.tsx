"use client";

import type { Artifact, ClinicalCase } from "@vaidya/shared-contracts";
import Link from "next/link";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { callWorkspaceApi, isObject, parseWorkspaceResponse } from "@/lib/workspace-session";
import { actionError } from "@/lib/membership-api";
import { BACKUP_NOTICE } from "./case-retention";
import { caseDocumentsLink, CASE_LINK, SELECT } from "./case-ui";

type FileRecord = Pick<Artifact, "id" | "filename" | "size_bytes" | "validation_status" | "data_classification">
  & Partial<Pick<Artifact, "kind" | "media_type">>;
interface ArtifactPage { items: FileRecord[]; next_cursor: string | null }

function isFile(value: unknown): value is FileRecord {
  return isObject(value) && typeof value.id === "string" && typeof value.filename === "string"
    && typeof value.size_bytes === "number"
    && (value.validation_status === "PENDING" || value.validation_status === "ACCEPTED" || value.validation_status === "REJECTED")
    && (value.data_classification === "SYNTHETIC" || value.data_classification === "DEIDENTIFIED" || value.data_classification === "UNCLASSIFIED");
}

function isPage(value: unknown): value is ArtifactPage {
  return isObject(value) && Array.isArray(value.items) && value.items.every(isFile)
    && (value.next_cursor === null || typeof value.next_cursor === "string");
}

const SIZE = new Intl.NumberFormat(undefined, { maximumFractionDigits: 1 });
const MIB = 1024 * 1024;

function formatSize(bytes: number): string {
  if (bytes >= MIB) return `${SIZE.format(bytes / MIB)} MiB`;
  if (bytes >= 1024) return `${SIZE.format(bytes / 1024)} KiB`;
  return `${SIZE.format(bytes)} B`;
}

function fileStatus(item: FileRecord): string {
  if (item.validation_status === "ACCEPTED") return "Available to download";
  if (item.validation_status === "REJECTED") return "Rejected by malware scanning";
  return item.data_classification === "UNCLASSIFIED"
    ? "Quarantined pending classification" : "Quarantined pending validation";
}

function isPdf(item: FileRecord): boolean {
  return item.kind === "CLINICAL_DOCUMENT" && item.media_type === "application/pdf";
}

type Props = {
  workspace: string; caseId: string; csrf: string;
  classification: ClinicalCase["data_classification"]; canUpload: boolean; canErase: boolean;
};

function ArtifactPanel({ workspace, caseId, csrf, classification, canUpload, canErase, pdfOnly = false }: Props & {
  pdfOnly?: boolean;
}) {
  const fieldId = useId();
  const [page, setPage] = useState<ArtifactPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [erasureId, setErasureId] = useState<string | null>(null);
  const [reload, setReload] = useState(0);
  const request = useRef<{ file: File; kind: string; classification: string; key: string } | null>(null);
  const base = `/workspaces/${encodeURIComponent(workspace)}`;
  const path = `${base}/cases/${encodeURIComponent(caseId)}/artifacts`;
  const visible = pdfOnly ? page?.items.filter(isPdf) : page?.items;

  useEffect(() => {
    const abort = new AbortController();
    callWorkspaceApi(path, { signal: abort.signal }).then((response) => parseWorkspaceResponse(response, isPage))
      .then((result) => { if (!abort.signal.aborted) setPage(result); })
      .catch((failure: unknown) => { if (!abort.signal.aborted) setError(actionError(failure, "Artifacts could not be loaded.")); })
      .finally(() => { if (!abort.signal.aborted) setLoading(false); });
    return () => abort.abort();
  }, [path, reload]);

  async function upload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy || (pdfOnly && (loading || !page))) return;
    const form = event.currentTarget;
    const input = form.elements.namedItem("artifact");
    const file = input instanceof HTMLInputElement ? input.files?.[0] : undefined;
    const values = new FormData(form);
    const document = pdfOnly || values.get("kind") === "document";
    const kind = document ? "CLINICAL_DOCUMENT" : "MEDICAL_IMAGE";
    const level = values.get("unclassified") === "on" ? "UNCLASSIFIED" : classification;
    if (!file?.size || file.size > (document ? 50 : 200) * MIB) {
      setError(document ? "Choose a nonempty PDF of at most 50 MiB." : "Choose a nonempty image of at most 200 MiB.");
      return;
    }
    if (request.current?.file !== file || request.current.kind !== kind || request.current.classification !== level) {
      request.current = { file, kind, classification: level, key: crypto.randomUUID() };
    }
    const body = new FormData();
    body.set("file", file);
    body.set("kind", kind);
    body.set("modality", document ? "DOCUMENT" : "OTHER");
    body.set("data_classification", level);
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const response = await callWorkspaceApi(path, {
        method: "POST", headers: { "x-csrf-token": csrf, "idempotency-key": request.current.key }, body,
      });
      const artifact = await parseWorkspaceResponse(response, isFile);
      setNotice(fileStatus(artifact));
      setPage((previous) => ({
        items: [artifact, ...(previous?.items.filter((item) => item.id !== artifact.id) ?? [])],
        next_cursor: previous?.next_cursor ?? null,
      }));
      if (artifact.validation_status !== "PENDING") {
        form.reset();
        request.current = null;
      }
    } catch (failure) {
      setError(actionError(failure, "The artifact could not be uploaded."));
    } finally {
      setBusy(false);
    }
  }

  async function more(cursor: string) {
    setBusy(true);
    setError("");
    try {
      const query = new URLSearchParams({ cursor });
      const result = await parseWorkspaceResponse(await callWorkspaceApi(`${path}?${query}`), isPage);
      setPage((previous) => {
        const items = previous?.items ?? [];
        return { items: [...items, ...result.items.filter((row) => !items.some(({ id }) => id === row.id))],
                 next_cursor: result.next_cursor };
      });
    } catch (failure) {
      setError(actionError(failure, "More artifacts could not be loaded."));
    } finally {
      setBusy(false);
    }
  }

  async function erase(id: string) {
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await callWorkspaceApi(`${base}/artifacts/${encodeURIComponent(id)}`, {
        method: "DELETE", headers: { "x-csrf-token": csrf },
      });
      setPage((previous) => previous && ({
        ...previous, items: previous.items.filter((item) => item.id !== id),
      }));
      setErasureId(null);
      setNotice("Artifact erasure requested.");
    } catch (failure) {
      setError(actionError(failure, "Artifact erasure could not be requested."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mt-4 grid max-w-3xl gap-4">
      {loading && <StatePanel state="loading" title={pdfOnly ? "Loading case PDFs" : "Loading artifacts"} />}
      {notice && <p role="status">{notice}</p>}
      {error && <StatePanel state="error" title="Artifact request failed" description={error}>
        <Button variant="secondary" className="mt-2" disabled={loading || busy} onClick={() => {
          if (pdfOnly) setPage(null);
          setError(""); setLoading(true); setReload((current) => current + 1);
        }}>{pdfOnly ? "Reload case PDFs" : "Reload artifacts"}</Button>
      </StatePanel>}
      {visible?.length === 0 && <StatePanel state="empty"
        title={pdfOnly ? (page?.next_cursor ? "No PDFs in the loaded results" : "No PDFs in this case") : "No artifacts yet"} />}
      {!!visible?.length && <ul aria-label={pdfOnly ? "Case PDFs" : "Case artifacts"} className="divide-y divide-line border-y border-line">
        {visible.map((item) => <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
          <div className="min-w-0">
            <p className="break-all font-medium">{item.filename}</p>
            <p className="text-sm text-muted">{formatSize(item.size_bytes)} · {fileStatus(item)}</p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {item.validation_status === "ACCEPTED" && isPdf(item) && (
              <Link className={CASE_LINK} aria-label={`View source for ${item.filename}`}
                href={caseDocumentsLink(workspace, caseId, item.id)}>View source</Link>
            )}
            {item.validation_status === "ACCEPTED" && item.kind === "MEDICAL_IMAGE"
              && (item.media_type === "image/png" || item.media_type === "image/jpeg") && (
              <Link className={CASE_LINK} aria-label={`View image for ${item.filename}`}
                href={`/imaging?${new URLSearchParams({ workspace, case: caseId, artifact: item.id })}`}>View image</Link>
            )}
            {item.validation_status === "ACCEPTED" && (
              <a className={CASE_LINK} href={`/api/v1${base}/artifacts/${encodeURIComponent(item.id)}/content`}
                download={item.filename} aria-label={`Download ${item.filename}`}>Download</a>
            )}
            {canErase && erasureId !== item.id && <Button variant="secondary" disabled={busy}
              onClick={() => setErasureId(item.id)} aria-label={`Erase ${item.filename}`}>Erase</Button>}
          </div>
          {canErase && erasureId === item.id && <div className="grid w-full justify-items-start gap-2">
            <p>This hides the artifact immediately and queues permanent deletion. {BACKUP_NOTICE}</p>
            <div className="flex flex-wrap gap-2">
              <Button disabled={busy} onClick={() => void erase(item.id)}>Confirm artifact erasure</Button>
              <Button variant="secondary" disabled={busy} onClick={() => setErasureId(null)}>Cancel</Button>
            </div>
          </div>}
        </li>)}
      </ul>}
      {page?.next_cursor && <Button variant="secondary" className="w-fit" disabled={busy} onClick={() => {
        if (page.next_cursor) void more(page.next_cursor);
      }}>{pdfOnly ? "Load more results" : "Load more artifacts"}</Button>}
      {canUpload && (!pdfOnly || (!loading && page)) && (
        <form className="grid max-w-lg gap-3 border-t border-line pt-4" onSubmit={(event) => void upload(event)}>
          <h3 className="text-lg font-semibold">{pdfOnly ? "Upload PDF" : "Upload artifact"}</h3>
          {!pdfOnly && <div className="grid gap-1">
            <label htmlFor={`${fieldId}-kind`}>File type</label>
            <select id={`${fieldId}-kind`} name="kind" className={SELECT} disabled={busy}>
              <option value="document">PDF document</option><option value="image">PNG or JPEG image</option>
            </select>
          </div>}
          <div className="grid gap-1">
            <label htmlFor={`${fieldId}-file`}>{pdfOnly ? "PDF file" : "Artifact file"}</label>
            <input id={`${fieldId}-file`} className="max-w-full" name="artifact" type="file"
              accept={pdfOnly ? "application/pdf,.pdf" : ".pdf,.png,.jpg,.jpeg"} required disabled={busy} />
          </div>
          <label className="flex items-center gap-2">
            <input type="checkbox" name="unclassified" disabled={busy} /> Hold as unclassified
          </label>
          <p className="text-sm text-muted">Upload synthetic or licensed, de-identified files only. Downloading requires a clean malware scan.</p>
          <Button type="submit" className="w-fit" disabled={busy}>{busy ? "Uploading…" : pdfOnly ? "Upload PDF" : "Upload artifact"}</Button>
        </form>
      )}
    </div>
  );
}

export function CasePdfArtifacts(props: Omit<Props, "canErase">) {
  return <ArtifactPanel {...props} canErase={false} pdfOnly />;
}

export function CaseArtifacts(props: Props) {
  const [open, setOpen] = useState(false);
  return (
    <details className="border-t border-line pt-4" onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="w-fit cursor-pointer font-medium">Artifacts</summary>
      {open && <ArtifactPanel {...props} />}
    </details>
  );
}
