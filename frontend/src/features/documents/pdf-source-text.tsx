"use client";

import { useEffect, useState } from "react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import type { TextContent } from "pdfjs-dist/types/src/display/api";
import { StatePanel } from "@/components/ui/state-panel";

const MAX_PAGE_TEXT_CHARS = 32_000;

type TextState = { text: string; truncated: boolean } | "error" | null;

export function PdfSourceText({ document, page }: { document: PDFDocumentProxy; page: number }) {
  const [open, setOpen] = useState(false);
  return (
    <details className="min-w-0 border border-line bg-surface p-3"
      onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="w-fit cursor-pointer font-medium">Read source text</summary>
      {open && <PageText key={page} document={document} page={page} />}
    </details>
  );
}

function PageText({ document, page }: { document: PDFDocumentProxy; page: number }) {
  const [state, setState] = useState<TextState>(null);

  useEffect(() => {
    let cancelled = false;
    let reader: ReadableStreamDefaultReader<TextContent> | undefined;

    async function readPage() {
      const pdfPage = await document.getPage(page);
      if (cancelled) return;
      const stream: ReadableStream<TextContent> = pdfPage.streamTextContent({ disableNormalization: true });
      reader = stream.getReader();
      let text = "";

      try {
        while (!cancelled) {
          const chunk = await reader.read();
          if (cancelled) return;
          if (chunk.done) {
            setState({ text, truncated: false });
            return;
          }
          for (const item of chunk.value.items) {
            if (!("str" in item)) continue;
            const segment = item.hasEOL ? item.str + "\n" : item.str;
            const remaining = MAX_PAGE_TEXT_CHARS - text.length;
            if (segment.length > remaining) {
              setState({ text: text + segment.slice(0, remaining), truncated: true });
              await reader.cancel().catch(() => undefined);
              return;
            }
            text += segment;
          }
        }
      } finally {
        reader.releaseLock();
        reader = undefined;
      }
    }

    void readPage().catch(() => {
      if (!cancelled) setState("error");
    });
    return () => {
      cancelled = true;
      void reader?.cancel().catch(() => undefined);
    };
  }, [document, page]);

  return (
    <section aria-label={`Source text for page ${page}`} className="mt-3 grid gap-2">
      <h3 className="font-semibold">Source text for page {page}</h3>
      {state === null && <StatePanel state="loading" title="Reading embedded text" />}
      {state === "error" && <StatePanel state="error" title="Embedded text could not be read" />}
      {state && state !== "error" && (
        <>
          {state.text.trim() ? (
            <>
              <p className="text-sm text-muted">Reading order and spacing may differ from the original page.</p>
              <p dir="auto" className="whitespace-pre-wrap wrap-anywhere">{state.text}</p>
            </>
          ) : !state.truncated && <StatePanel state="empty" title="No embedded text found on this page"
            description="Use the page preview for scanned or image-only content." />}
          {state.truncated && <p className="text-sm text-muted">The text preview limit was reached. Download the PDF for the full page.</p>}
        </>
      )}
    </section>
  );
}
