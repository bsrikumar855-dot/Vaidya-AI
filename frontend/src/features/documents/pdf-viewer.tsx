"use client";

import { ApiRequestError } from "@vaidya/api-client";
import { useEffect, useRef, useState } from "react";
import type { PDFDocumentLoadingTask, PDFDocumentProxy, RenderTask } from "pdfjs-dist";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { callWorkspaceApi } from "@/lib/workspace-session";
import { PdfPreviewTooLarge, readPdfContent } from "./pdf-content";
import { PdfOutline } from "./pdf-outline";
import { PdfPageList } from "./pdf-page-list";
import { PdfSourceText } from "./pdf-source-text";

const PREVIEW_TIMEOUT_MS = 120_000;
const MAX_CANVAS_EDGE = 4096;
const MAX_CANVAS_PIXELS = 8 * 1024 * 1024;
const ZOOM_LEVELS = [75, 100, 125, 150, 200] as const;

type PreviewFailure = "denied" | "password" | "oversized" | "invalid" | "request" | "timeout";
type LoadState =
  | { status: "ready"; document: PDFDocumentProxy; annotationMode: number }
  | { status: "failed"; reason: PreviewFailure };

const FAILURES: Record<PreviewFailure, { title: string; description?: string; retry?: boolean }> = {
  denied: { title: "PDF preview unavailable", description: "Return to the case to check whether the document is still available." },
  password: { title: "This PDF is password-protected", description: "Download the original PDF and open it with its password." },
  oversized: { title: "This PDF exceeds the preview limit", description: "Download the PDF to read it. The preview supports files up to 50 MiB." },
  invalid: { title: "This PDF could not be read", description: "Check the original PDF for damage or upload a readable copy." },
  request: { title: "PDF preview could not be loaded", description: "Try again or use the download link to open the original PDF.", retry: true },
  timeout: { title: "PDF preview timed out", description: "Try again or use the download link to open the original PDF.", retry: true },
};

export function PdfViewer({ contentPath, initialPage }: { contentPath: string; initialPage: number }) {
  const [state, setState] = useState<LoadState | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    let loading: PDFDocumentLoadingTask | undefined;
    let worker: Worker | undefined;
    let disposed = false;
    let invalidPdf: typeof import("pdfjs-dist").InvalidPDFException | undefined;
    const timeout = window.setTimeout(() => fail("timeout"), PREVIEW_TIMEOUT_MS);

    function dispose() {
      if (disposed) return;
      disposed = true;
      if (!loading) {
        worker?.terminate();
        return;
      }
      // A stalled parser may never acknowledge PDF.js teardown.
      const terminate = window.setTimeout(() => worker?.terminate(), 1_000);
      void loading.destroy().catch(() => undefined).finally(() => {
        window.clearTimeout(terminate);
        worker?.terminate();
      });
    }

    function fail(reason: PreviewFailure) {
      if (abort.signal.aborted) return;
      abort.abort();
      window.clearTimeout(timeout);
      setState({ status: "failed", reason });
      dispose();
    }

    async function load() {
      const response = await callWorkspaceApi(contentPath, { signal: abort.signal });
      const data = await readPdfContent(response);
      if (!data.length) {
        fail("invalid");
        return;
      }

      const { AnnotationMode, getDocument, InvalidPDFException, PDFWorker, VerbosityLevel } = await import("pdfjs-dist");
      if (abort.signal.aborted) return;
      invalidPdf = InvalidPDFException;
      worker = new Worker(new URL("pdfjs-dist/build/pdf.worker.mjs", import.meta.url), { type: "module" });
      worker.addEventListener("error", () => fail("request"), { once: true });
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
      loading.onPassword = () => fail("password");
      const document = await loading.promise;
      if (!abort.signal.aborted) {
        window.clearTimeout(timeout);
        setState({ status: "ready", document, annotationMode: AnnotationMode.DISABLE });
      }
    }

    void load().catch((error: unknown) => {
      const denied = error instanceof ApiRequestError && [401, 403, 404].includes(error.status);
      if (denied) fail("denied");
      else if (error instanceof PdfPreviewTooLarge) fail("oversized");
      else if (invalidPdf && error instanceof invalidPdf) fail("invalid");
      else fail("request");
    });

    return () => {
      abort.abort();
      window.clearTimeout(timeout);
      dispose();
    };
  }, [contentPath, attempt]);

  if (!state) return <StatePanel state="loading" title="Loading PDF preview" />;
  if (state.status === "ready") {
    return <PdfPages document={state.document} annotationMode={state.annotationMode} initialPage={initialPage} />;
  }
  const failure = FAILURES[state.reason];
  return (
    <StatePanel state={state.reason === "denied" ? "unavailable" : "error"}
      title={failure.title} description={failure.description}>
      {failure.retry && <Button variant="secondary" className="mt-2" onClick={() => {
        setState(null);
        setAttempt((value) => value + 1);
      }}>Retry PDF preview</Button>}
    </StatePanel>
  );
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

  function focusPage(next: number) {
    showPage(next);
    scrollArea.current?.focus();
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
      <PdfPageList document={document} page={page} onNavigate={focusPage} />
      <PdfOutline document={document} page={page} onNavigate={focusPage} />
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
