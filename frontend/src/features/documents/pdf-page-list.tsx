"use client";

import { useEffect, useState } from "react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import { Button } from "@/components/ui/button";

const PAGES_PER_RANGE = 20;
const MAX_LABEL_LENGTH = 80;

type Props = { document: PDFDocumentProxy; page: number; onNavigate: (page: number) => void };

export function PdfPageList({ document, page, onNavigate }: Props) {
  const [open, setOpen] = useState(false);
  const [labels, setLabels] = useState<string[] | null | undefined>();

  useEffect(() => {
    if (!open || labels !== undefined) return;
    let cancelled = false;
    void document.getPageLabels().then((result) => {
      if (!cancelled) setLabels(result);
    }).catch(() => {
      if (!cancelled) setLabels(null);
    });
    return () => { cancelled = true; };
  }, [document, labels, open]);

  return (
    <details className="min-w-0 border border-line bg-surface p-3"
      onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="w-fit cursor-pointer font-medium">Page list</summary>
      {open && (
        <PageRange key={page} page={page} pageCount={document.numPages} labels={labels} onNavigate={onNavigate} />
      )}
    </details>
  );
}

function PageRange({ page, pageCount, labels, onNavigate }: {
  page: number; pageCount: number; labels: string[] | null | undefined; onNavigate: (page: number) => void;
}) {
  const [start, setStart] = useState(() => Math.floor((page - 1) / PAGES_PER_RANGE) * PAGES_PER_RANGE + 1);
  const end = Math.min(start + PAGES_PER_RANGE - 1, pageCount);
  const positions = Array.from({ length: end - start + 1 }, (_, index) => start + index);

  return (
    <nav aria-label="PDF page list" className="mt-3 grid gap-2">
      <div className="flex flex-wrap items-center gap-2">
        {pageCount > PAGES_PER_RANGE && (
          <Button variant="secondary" disabled={start === 1} onClick={() => setStart(start - PAGES_PER_RANGE)}>
            Previous page range
          </Button>
        )}
        <p role="status" className="text-sm text-muted">Pages {start}–{end} of {pageCount}</p>
        {pageCount > PAGES_PER_RANGE && (
          <Button variant="secondary" disabled={end === pageCount} onClick={() => setStart(start + PAGES_PER_RANGE)}>
            Next page range
          </Button>
        )}
      </div>
      <ul className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {positions.map((position) => {
          const label = labels?.[position - 1]?.trim().slice(0, MAX_LABEL_LENGTH);
          const printedLabel = label && label !== String(position) ? label : null;
          const current = position === page;
          return (
            <li key={position} className="min-w-0">
              <Button variant={current ? "primary" : "secondary"} aria-current={current ? "page" : undefined}
                aria-label={printedLabel ? `Page ${position}, ${printedLabel}` : undefined}
                onClick={() => onNavigate(position)} className="w-full text-start wrap-anywhere">
                Page {position}{printedLabel && <span className="block text-sm font-normal">{printedLabel}</span>}
              </Button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
