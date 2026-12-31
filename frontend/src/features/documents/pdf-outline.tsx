"use client";

import { useEffect, useState } from "react";
import type { PDFDocumentProxy } from "pdfjs-dist";
import { StatePanel } from "@/components/ui/state-panel";
import { isObject } from "@/lib/workspace-session";

const MAX_BOOKMARKS = 100;
const MAX_DEPTH = 8;
const MAX_TITLE_LENGTH = 200;

type Bookmark = { title: string; page: number | null; items: Bookmark[] };
type Outline = { items: Bookmark[]; limited: boolean };

async function destinationPage(document: PDFDocumentProxy, destination: unknown): Promise<number | null> {
  try {
    const target: unknown = typeof destination === "string" ? await document.getDestination(destination) : destination;
    if (!Array.isArray(target)) return null;
    const reference: unknown = target[0];
    let index: number;
    if (typeof reference === "number") {
      index = reference;
    } else if (isObject(reference) && typeof reference.num === "number" && typeof reference.gen === "number"
      && Number.isSafeInteger(reference.num) && Number.isSafeInteger(reference.gen) && reference.num > 0 && reference.gen >= 0) {
      index = await document.getPageIndex({ num: reference.num, gen: reference.gen });
    } else {
      return null;
    }
    return Number.isInteger(index) && index >= 0 && index < document.numPages ? index + 1 : null;
  } catch {
    return null;
  }
}

async function readOutline(document: PDFDocumentProxy, signal: AbortSignal): Promise<Outline> {
  let remaining = MAX_BOOKMARKS;
  let limited = false;

  async function readItems(items: unknown[], depth: number): Promise<Bookmark[]> {
    const bookmarks: Bookmark[] = [];
    for (const item of items) {
      if (signal.aborted) break;
      if (remaining <= 0 || depth >= MAX_DEPTH) {
        limited = true;
        break;
      }
      remaining -= 1;
      if (!isObject(item)) continue;
      const children = Array.isArray(item.items) ? await readItems(item.items, depth + 1) : [];
      // Only follow PDF destinations. External actions can still serve as group labels for internal children.
      const internal = !item.url && !item.unsafeUrl && item.dest != null;
      if (!internal && !children.length) continue;
      const title = typeof item.title === "string" ? item.title.trim().slice(0, MAX_TITLE_LENGTH) : "";
      const page = internal && !signal.aborted ? await destinationPage(document, item.dest) : null;
      bookmarks.push({ title: title || "Untitled bookmark", page, items: children });
    }
    return bookmarks;
  }

  const source = await document.getOutline();
  const items = await readItems(source ?? [], 0);
  return { items, limited };
}

export function PdfOutline({ document, page, onNavigate }: {
  document: PDFDocumentProxy; page: number; onNavigate: (page: number) => void;
}) {
  const [opened, setOpened] = useState(false);
  const [state, setState] = useState<Outline | "error" | null>(null);

  useEffect(() => {
    if (!opened || state !== null) return;
    const abort = new AbortController();
    void readOutline(document, abort.signal).then((outline) => {
      if (!abort.signal.aborted) setState(outline);
    }).catch(() => {
      if (!abort.signal.aborted) setState("error");
    });
    return () => abort.abort();
  }, [document, opened, state]);

  return (
    <details className="min-w-0 border border-line bg-surface p-3"
      onToggle={(event) => setOpened(event.currentTarget.open)}>
      <summary className="w-fit cursor-pointer font-medium">Document bookmarks</summary>
      {opened && (
        <nav aria-label="PDF bookmarks" className="mt-3 grid gap-2">
          {state === null && <StatePanel state="loading" title="Loading bookmarks" />}
          {state === "error" && <StatePanel state="error" title="Document bookmarks could not be read" />}
          {state && state !== "error" && (
            <>
              {state.items.length
                ? <BookmarkList items={state.items} page={page} onNavigate={onNavigate} />
                : <StatePanel state="empty" title={state.limited
                  ? "No internal bookmarks found within the preview limit" : "No internal bookmarks in this document"} />}
              {state.limited && <p className="text-sm text-muted">The bookmark preview limit was reached.</p>}
            </>
          )}
        </nav>
      )}
    </details>
  );
}

function BookmarkList({ items, page, onNavigate }: {
  items: Bookmark[]; page: number; onNavigate: (page: number) => void;
}) {
  return (
    <ul className="grid list-disc gap-1 ps-4">
      {items.map((item, index) => {
        const targetPage = item.page;
        return (
          <li key={index} className="min-w-0 wrap-anywhere">
            {targetPage === null ? (
              <span>{item.title}{!item.items.length && <span className="text-muted"> · Page unavailable</span>}</span>
            ) : (
              <button type="button" aria-current={targetPage === page ? "page" : undefined}
                onClick={() => onNavigate(targetPage)} className="min-h-10 text-start text-accent underline">
                {item.title} <span className="text-muted">· Page {targetPage}</span>
              </button>
            )}
            {item.items.length > 0 && <BookmarkList items={item.items} page={page} onNavigate={onNavigate} />}
          </li>
        );
      })}
    </ul>
  );
}
