"use client";

import { ApiRequestError } from "@vaidya/api-client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { caseLink, CASE_LINK } from "@/features/cases/case-ui";
import { callWorkspaceApi, isObject, parseWorkspaceResponse } from "@/lib/workspace-session";

const MAX_IMAGE_BYTES = 200 * 1024 * 1024;
const MAX_ZOOM = 300;
const ZOOM_STEP = 25;

type Source =
  | { status: "unavailable" | "error" }
  | { status: "ready"; filename: string; url: string };

export function ImageSource({ workspace, caseId, artifactId }: {
  workspace: string; caseId: string; artifactId: string;
}) {
  const [state, setState] = useState<Source | null>(null);
  const [attempt, setAttempt] = useState(0);
  const path = `/workspaces/${encodeURIComponent(workspace)}/artifacts/${encodeURIComponent(artifactId)}`;

  useEffect(() => {
    const abort = new AbortController();
    let url: string | undefined;

    async function load() {
      const metadata = await parseWorkspaceResponse(
        await callWorkspaceApi(path, { signal: abort.signal }), isObject,
      );
      if (abort.signal.aborted) return;
      const { filename, media_type: type, size_bytes: size } = metadata;
      if (metadata.id !== artifactId || metadata.workspace_id !== workspace || metadata.case_id !== caseId
        || metadata.kind !== "MEDICAL_IMAGE" || metadata.validation_status !== "ACCEPTED"
        || (type !== "image/png" && type !== "image/jpeg") || typeof filename !== "string"
        || typeof size !== "number" || !Number.isSafeInteger(size) || size <= 0 || size > MAX_IMAGE_BYTES) {
        setState({ status: "unavailable" });
        return;
      }
      const response = await callWorkspaceApi(`${path}/content`, { signal: abort.signal });
      if (Number(response.headers.get("content-length")) !== size) {
        void response.body?.cancel().catch(() => undefined);
        throw new Error("Unexpected image content length");
      }
      const image = await response.blob();
      if (abort.signal.aborted) return;
      if (image.size !== size) throw new Error("Incomplete image content");
      url = URL.createObjectURL(image.slice(0, size, type));
      setState({ status: "ready", filename, url });
    }

    void load().catch((error: unknown) => {
      if (abort.signal.aborted) return;
      const denied = error instanceof ApiRequestError && [401, 403, 404].includes(error.status);
      setState({ status: denied ? "unavailable" : "error" });
    });
    return () => {
      abort.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [workspace, caseId, artifactId, path, attempt]);

  return (
    <div className="grid min-w-0 gap-4">
      <Link href={caseLink(workspace, caseId)} className={CASE_LINK}>Back to case</Link>
      {state === null && <StatePanel state="loading" title="Loading source image" />}
      {state?.status === "unavailable" && <StatePanel state="unavailable" title="Image source unavailable" />}
      {state?.status === "error" && (
        <StatePanel state="error" title="Image source could not be loaded">
          <Button variant="secondary" className="mt-2" onClick={() => {
            setState(null);
            setAttempt((value) => value + 1);
          }}>Retry image preview</Button>
        </StatePanel>
      )}
      {state?.status === "ready" && (
        <>
          <section className="grid min-w-0 gap-3 border border-line bg-surface p-4" aria-labelledby="source-image">
            <h2 id="source-image" className="font-semibold">Source image</h2>
            <p className="wrap-anywhere">{state.filename}</p>
            <a className={CASE_LINK} href={`/api/v1${path}/content`} download={state.filename}>Download original</a>
            <ImagePreview url={state.url} filename={state.filename} />
          </section>
          <StatePanel state="unavailable" title="Image analysis unavailable" />
        </>
      )}
    </div>
  );
}

function ImagePreview({ url, filename }: { url: string; filename: string }) {
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [zoom, setZoom] = useState(100);
  const viewport = useRef<HTMLDivElement>(null);

  return (
    <>
      {status === "loading" && <StatePanel state="loading" title="Decoding source image" />}
      {status === "error" && <StatePanel state="error" title="Image could not be decoded"
        description="Use the original download to inspect the file." />}
      {status === "ready" && (
        <div role="group" aria-label="Image zoom" className="flex flex-wrap items-center gap-2">
          <Button variant="secondary" disabled={zoom === 100} onClick={() => setZoom(zoom - ZOOM_STEP)}>Zoom out</Button>
          <output aria-label="Image scale">{zoom}%</output>
          <Button variant="secondary" disabled={zoom === MAX_ZOOM} onClick={() => setZoom(zoom + ZOOM_STEP)}>Zoom in</Button>
          <Button variant="secondary" onClick={() => {
            setZoom(100);
            viewport.current?.scrollTo(0, 0);
          }}>Reset zoom</Button>
        </div>
      )}
      <div ref={viewport} role="region" aria-label="Image preview" tabIndex={0} hidden={status !== "ready"}
        className="max-h-[70vh] min-w-0 overflow-auto border border-line">
        {/* Private image bytes use a local blob URL and bypass the Next image optimizer. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src={url} alt={`Source image: ${filename}`} className="block h-auto max-w-none"
          style={{ width: `${zoom}%` }} onLoad={() => setStatus("ready")} onError={() => setStatus("error")} />
      </div>
    </>
  );
}
