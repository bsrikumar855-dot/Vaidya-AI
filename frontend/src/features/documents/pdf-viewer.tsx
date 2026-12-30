"use client";

import { ApiRequestError } from "@vaidya/api-client";
import { useEffect, useRef, useState } from "react";
import type { PDFDocumentLoadingTask, PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { callWorkspaceApi } from "@/lib/workspace-session";
import { PdfOutline } from "./pdf-outline";
import { PdfSourceText } from "./pdf-source-text";

const MAX_PDF_BYTES = 50 * 1024 * 1024;
const MAX_CANVAS_EDGE = 4096;
const MAX_CANVAS_PIXELS = 8 * 1024 * 1024;
const ZOOM_LEVELS = [75, 100, 125, 150, 200] as const;

type LoadState =
  | { status: "ready"; document: PDFDocumentProxy; annotationMode: number }
  | { status: "unavailable" | "error" };

export function PdfViewer({ contentPath, initialPage }: { contentPath: string; initialPage: number }) {
  const [state, setState] = useState<LoadState | null>(null);

  useEffect(() => {
    const abort = new AbortController();
    let loading: PDFDocumentLoadingTask | undefined;
    let worker: Worker | undefined;
    let disposed = false;

    function dispose() {
      if (disposed) return;
      disposed = true;
      if (loading) void loading.destroy().catch(() => undefined).finally(() => worker?.terminate());
      else worker?.terminate();
    }

    async function load() {
      const response = await callWorkspaceApi(contentPath, { signal: abort.signal });
      const declaredSize = Number(response.headers.get("content-length"));
      if (declaredSize > MAX_PDF_BYTES) throw new Error("PDF exceeds preview limit");
      const data = new Uint8Array(await response.arrayBuffer());
      if (!data.length || data.length > MAX_PDF_BYTES) throw new Error("Invalid PDF size");

      const { AnnotationMode, getDocument, PDFWorker, VerbosityLevel } = await import("pdfjs-dist");
      if (abort.signal.aborted) return;
      worker = new Worker(new URL("pdfjs-dist/build/pdf.worker.mjs", import.meta.url), { type: "module" });
      worker.addEventListener("error", () => {
        if (!abort.signal.aborted) setState({ status: "error" });
        worker?.terminate();
        dispose();
      }, { once: true });
      const pdfWorker = PDFWorker.create({ port: worker });
      loading = getDocument({
        data,
        worker: pdfWorker,
        enableXfa: false,
        useWasm: false,
        stopAtErrors: true,
        verbosity: VerbosityLevel.ERRORS,
        cMapUrl: "/pdf-resources/cmaps/",
        cMapPacked: true,
        standardFontDataUrl: "/pdf-resources/standard_fonts/",
        useWorkerFetch: false,
      });
      // Password-protected documents are outside the inline preview flow.
      loading.onPassword = () => {
        if (!abort.signal.aborted) setState({ status: "error" });
        dispose();
      };
      const document = await loading.promise;
      if (!abort.signal.aborted) {
        setState({ status: "ready", document, annotationMode: AnnotationMode.DISABLE });
      }
    }

    void load().catch((error: unknown) => {
      if (abort.signal.aborted) return;
      const denied = error instanceof ApiRequestError && [401, 403, 404].includes(error.status);
      setState({ status: denied ? "unavailable" : "error" });
      dispose();
    });

    return () => {
      abort.abort();
      dispose();
    };
  }, [contentPath]);

  if (!state) return <StatePanel state="loading" title="Loading PDF preview" />;
  if (state.status === "unavailable") return <StatePanel state="unavailable" title="PDF preview unavailable" />;
  if (state.status === "ready") {
    return <PdfPages document={state.document} annotationMode={state.annotationMode} initialPage={initialPage} />;
  }
  return <StatePanel state="error" title="PDF preview could not be loaded" />;
}

function PdfPages({ document, annotationMode, initialPage }: {
  document: PDFDocumentProxy; annotationMode: number; initialPage: number;
}) {
  const [page, setPage] = useState(Math.min(initialPage, document.numPages));
  const [zoomIndex, setZoomIndex] = useState(1);
  const zoom = ZOOM_LEVELS[zoomIndex] ?? 100;
  const scrollArea = useRef<HTMLDivElement>(null);

  const pageLink = new URL(window.location.href);
  pageLink.searchParams.set("page", String(page));

  function showPage(next: number) {
    if (!Number.isInteger(next) || next < 1 || next > document.numPages) return;
    scrollArea.current?.scrollTo(0, 0);
    setPage(next);
  }

  return (
    <div className="grid min-w-0 gap-3">
      <div role="group" aria-label="PDF controls" className="flex flex-wrap items-center gap-2">
        <Button variant="secondary" disabled={page <= 1} onClick={() => showPage(page - 1)}>Previous page</Button>
        <form className="flex items-center gap-2" onSubmit={(event) => {
          event.preventDefault();
          showPage(Number(new FormData(event.currentTarget).get("page")));
        }}>
          <label htmlFor="pdf-page-number">Page</label>
          <input key={page} id="pdf-page-number" name="page" type="number" min={1} max={document.numPages}
            required defaultValue={page} className="w-20 rounded-md border border-control bg-surface px-2 py-2" />
          <span>of {document.numPages}</span>
          <Button variant="secondary" type="submit">Go</Button>
        </form>
        <Button variant="secondary" disabled={page >= document.numPages} onClick={() => showPage(page + 1)}>Next page</Button>
        <Button variant="secondary" disabled={zoomIndex === 0} onClick={() => setZoomIndex(zoomIndex - 1)}>Zoom out</Button>
        <output aria-label="PDF zoom">{zoom}%</output>
        <Button variant="secondary" disabled={zoomIndex === ZOOM_LEVELS.length - 1}
          onClick={() => setZoomIndex(zoomIndex + 1)}>Zoom in</Button>
        <a href={pageLink.search} className="text-sm underline">Link to page {page}</a>
      </div>
      <PdfOutline document={document} page={page} onNavigate={(target) => {
        showPage(target);
        scrollArea.current?.focus();
      }} />
      <div ref={scrollArea} role="region" aria-label="PDF page preview" tabIndex={0}
        className="max-h-[70vh] min-w-0 overflow-auto border border-line bg-surface p-2">
        <PdfPage key={`${page}/${zoom}`} document={document} page={page} zoom={zoom} annotationMode={annotationMode} />
      </div>
      <PdfSourceText document={document} page={page} />
    </div>
  );
}

function PdfPage({ document, page, zoom, annotationMode }: {
  document: PDFDocumentProxy; page: number; zoom: number; annotationMode: number;
}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");

  useEffect(() => {
    const element = canvas.current;
    if (!element) return;
    let cancelled = false;
    let render: RenderTask | undefined;

    void document.getPage(page).then((pdfPage) => {
      if (cancelled) return;
      const native = pdfPage.getViewport({ scale: 1 });
      const scale = Math.min(zoom / 100, MAX_CANVAS_EDGE / Math.max(native.width, native.height),
        Math.sqrt(MAX_CANVAS_PIXELS / (native.width * native.height)));
      const viewport = pdfPage.getViewport({ scale });
      element.width = Math.max(1, Math.floor(viewport.width));
      element.height = Math.max(1, Math.floor(viewport.height));
      render = pdfPage.render({ canvas: element, viewport, annotationMode });
      return render.promise;
    }).then(() => {
      if (!cancelled) setState("ready");
    }).catch(() => {
      if (!cancelled) setState("error");
    });

    return () => {
      cancelled = true;
      render?.cancel();
      element.width = 0;
      element.height = 0;
    };
  }, [document, page, zoom, annotationMode]);

  return (
    <>
      {state === "loading" && <StatePanel state="loading" title={`Rendering page ${page}`} />}
      {state === "error" && <StatePanel state="error" title={`Page ${page} could not be rendered`} />}
      <canvas ref={canvas} hidden={state !== "ready"} className="max-w-none"
        role="img" aria-label={`PDF page ${page}`} />
    </>
  );
}
