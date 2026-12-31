"use client";

import type { ClinicalCase } from "@vaidya/shared-contracts";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { TextField } from "@/components/ui/text-field";
import { createCase, DEFAULT_CASE_FILTERS, listCases, type CaseFilters, type CasePage, type NewCase } from "@/lib/cases-api";
import { listWorkspaces, loadSession, type WorkspaceSummary } from "@/lib/workspace-session";
import { canEditCases, CaseError, caseLink, CASE_LINK, SELECT } from "./case-ui";

type Directory =
  | { state: "loading" }
  | { state: "error"; error: unknown }
  | { state: "workspaces"; workspaces: WorkspaceSummary[] }
  | { state: "ready"; workspaces: WorkspaceSummary[]; workspace: WorkspaceSummary; page: CasePage; csrf: string };

export function CaseDirectory({ preferredWorkspace }: { preferredWorkspace?: string }) {
  const [directory, setDirectory] = useState<Directory>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  const [action, setAction] = useState<"create" | "more" | "search" | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState<{ value: unknown } | null>(null);
  const [filters, setFilters] = useState<CaseFilters>(DEFAULT_CASE_FILTERS);
  const [order, setOrder] = useState("updated");
  const request = useRef<{ input: string; key: string } | null>(null);

  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const session = await loadSession(abort.signal);
        const firstPage = await listWorkspaces(undefined, abort.signal);
        const workspaces = [...firstPage.items];
        const seen = new Set<string>();
        let cursor = firstPage.next_cursor;
        while (cursor && !seen.has(cursor)) {
          seen.add(cursor);
          const next = await listWorkspaces(cursor, abort.signal);
          workspaces.push(...next.items);
          cursor = next.next_cursor;
        }
        const workspace = preferredWorkspace
          ? workspaces.find(({ id }) => id === preferredWorkspace)
          : workspaces[0];
        if (!workspace) {
          if (!abort.signal.aborted) setDirectory({ state: "workspaces", workspaces });
          return;
        }
        const page = await listCases(workspace.id, DEFAULT_CASE_FILTERS, undefined, abort.signal);
        if (!abort.signal.aborted) setDirectory({ state: "ready", workspace, workspaces, page, csrf: session.csrf_token });
      } catch (failure) {
        if (!abort.signal.aborted) setDirectory({ state: "error", error: failure });
      }
    }
    void load();
    return () => abort.abort();
  }, [attempt, preferredWorkspace]);

  if (directory.state === "loading") return <StatePanel state="loading" title="Loading cases" />;
  if (directory.state === "error") {
    return <CaseError error={directory.error} onRetry={() => {
      setDirectory({ state: "loading" });
      setAttempt((current) => current + 1);
    }} />;
  }

  const selected = directory.state === "ready" ? directory.workspace.id : undefined;
  const selector = directory.workspaces.length > 0 && (
    <form method="get" action="/cases" className="flex flex-wrap items-end gap-2">
      <label className="grid gap-1.5 font-medium">
        Workspace
        <select className={SELECT} name="workspace" defaultValue={selected ?? ""} required>
          {!selected && <option value="">Choose a workspace</option>}
          {directory.workspaces.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
        </select>
      </label>
      <Button type="submit" variant="secondary">Open workspace</Button>
    </form>
  );

  if (directory.state === "workspaces") {
    return (
      <div className="grid gap-4">
        {selector || <Link href="/onboarding" className={CASE_LINK}>Set up a workspace</Link>}
        <StatePanel state="empty" title={preferredWorkspace ? "That workspace is unavailable" : "No workspaces yet"} />
      </div>
    );
  }

  const { workspace, workspaces, page, csrf } = directory;
  const cases = [...page.items];
  if (order === "name") cases.sort((a, b) => a.title.localeCompare(b.title));

  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (action) return;
    const form = event.currentTarget;
    const values = new FormData(form);
    const title = String(values.get("title") ?? "").trim();
    const pseudonym = String(values.get("pseudonym") ?? "").trim();
    const classification = values.get("classification");
    if (!title || !/^[a-z0-9_-]{1,64}$/i.test(pseudonym)
      || (classification !== "SYNTHETIC" && classification !== "DEIDENTIFIED")) {
      setNotice("Enter a title, a valid pseudonym and a data classification.");
      return;
    }
    const input: NewCase = { title, subject_pseudonym: pseudonym, data_classification: classification };
    const body = JSON.stringify(input);
    if (request.current?.input !== body) request.current = { input: body, key: crypto.randomUUID() };
    setAction("create");
    setError(null);
    setNotice("");
    try {
      const item = await createCase(workspace.id, input, csrf, request.current.key);
      if (!filters.search && ["current", "all", "OPEN"].includes(filters.status)) {
        setDirectory({
          state: "ready", workspace, workspaces, csrf,
          page: { ...page, items: [item, ...page.items.filter(({ id }) => id !== item.id)] },
        });
      }
      request.current = null;
      form.reset();
      setNotice(`Created ${item.title}.`);
    } catch (failure) {
      setError({ value: failure });
    } finally {
      setAction(null);
    }
  }

  async function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (action) return;
    const values = new FormData(event.currentTarget);
    const selectedStatus = values.get("status");
    const status = selectedStatus === "all" || selectedStatus === "OPEN" || selectedStatus === "CLOSED"
      || selectedStatus === "ARCHIVED" ? selectedStatus : "current";
    const requested: CaseFilters = { search: String(values.get("query") ?? "").trim(), status };
    setAction("search");
    setError(null);
    setNotice("");
    try {
      const result = await listCases(workspace.id, requested);
      setDirectory({ state: "ready", workspace, workspaces, csrf, page: result });
      setFilters(requested);
    } catch (failure) {
      setError({ value: failure });
    } finally {
      setAction(null);
    }
  }

  async function more() {
    if (!page.next_cursor || action) return;
    setAction("more");
    setError(null);
    try {
      const next = await listCases(workspace.id, filters, page.next_cursor);
      const current = new Set(page.items.map(({ id }) => id));
      setDirectory({
        state: "ready", workspace, workspaces, csrf,
        page: { ...next, items: [...page.items, ...next.items.filter(({ id }) => !current.has(id))] },
      });
    } catch (failure) {
      setError({ value: failure });
    } finally {
      setAction(null);
    }
  }

  function row(item: ClinicalCase) {
    return (
      <li key={item.id} className="grid gap-1 py-3 md:grid-cols-[minmax(0,1fr)_auto]">
        <div className="min-w-0">
          <Link href={caseLink(workspace.id, item.id)} className={`break-words font-medium ${CASE_LINK}`}>{item.title}</Link>
          <p className="break-all text-sm text-muted">{item.subject_pseudonym}</p>
        </div>
        <span className="text-sm text-muted">{item.status.toLowerCase()}</span>
      </li>
    );
  }

  return (
    <div className="grid gap-6">
      {selector}
      {error && <CaseError error={error.value} />}
      {notice && <p role="status">{notice}</p>}
      <section className="grid gap-4" aria-labelledby="case-list-heading">
        <h2 id="case-list-heading" className="text-xl font-semibold">{workspace.name}</h2>
          <form className="flex flex-wrap items-end gap-3" onSubmit={(event) => void search(event)}>
            <TextField label="Search cases" name="query" type="search" maxLength={200} autoComplete="off"
              hint="Enter a case title or subject pseudonym." />
            <label className="grid gap-1.5 font-medium">Status
              <select className={SELECT} name="status" defaultValue="current">
                <option value="current">Open and closed</option><option value="all">All statuses</option>
                <option value="OPEN">Open</option>
                <option value="CLOSED">Closed</option><option value="ARCHIVED">Archived</option>
              </select>
            </label>
            <Button type="submit" disabled={action !== null}>{action === "search" ? "Searching…" : "Search"}</Button>
            <label className="grid gap-1.5 font-medium">Order
              <select className={SELECT} value={order} onChange={(event) => setOrder(event.target.value)}>
                <option value="updated">Newest first</option><option value="name">Title within loaded results</option>
              </select>
            </label>
          </form>
        {action === "search" ? <StatePanel state="loading" title="Searching cases" />
          : cases.length ? <ul className="divide-y divide-line border-y border-line">{cases.map(row)}</ul>
            : <StatePanel state="empty" title={filters.search || filters.status !== "current" ? "No cases match" : "No cases yet"} />}
        {action !== "search" && page.next_cursor && (
          <Button variant="secondary" className="w-fit" disabled={action !== null} onClick={() => void more()}>
            {action === "more" ? "Loading…" : "Load more cases"}
          </Button>
        )}
      </section>
      {canEditCases(workspace.my_roles) && (
        <form className="grid max-w-lg gap-4 border-t border-line pt-5" onSubmit={(event) => void create(event)}>
          <h2 className="text-xl font-semibold">Create a case</h2>
          <TextField label="Case title" name="title" maxLength={200} required disabled={action !== null} />
          <TextField
            label="Subject pseudonym"
            name="pseudonym"
            hint="Use a made-up label with letters, numbers, hyphens or underscores."
            maxLength={64}
            required
            disabled={action !== null}
          />
          <label className="grid gap-1.5 font-medium">Data classification
            <select name="classification" className={SELECT} defaultValue="" required disabled={action !== null}>
              <option value="">Choose a classification</option>
              <option value="SYNTHETIC">Synthetic</option>
              <option value="DEIDENTIFIED">De-identified</option>
            </select>
          </label>
          <Button type="submit" className="w-fit" disabled={action !== null}>
            {action === "create" ? "Creating case…" : "Create case"}
          </Button>
        </form>
      )}
    </div>
  );
}
