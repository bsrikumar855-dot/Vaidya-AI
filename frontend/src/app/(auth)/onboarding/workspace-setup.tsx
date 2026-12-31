"use client";

import { ApiRequestError } from "@vaidya/api-client";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { TextField } from "@/components/ui/text-field";
import { Invitations } from "@/features/access/invitations";
import {
  createWorkspace,
  endSession,
  listWorkspaces,
  loadSession,
  type WorkspacePage,
  type WorkspaceSession,
} from "@/lib/workspace-session";

type Setup =
  | { state: "loading" }
  | { state: "signed-out" }
  | { state: "error"; message: string }
  | { state: "ready"; session: WorkspaceSession; page: WorkspacePage };

type Operation = "create" | "sign-out" | "more";

const LINK = "w-fit text-link underline underline-offset-4";

function errorText(error: unknown, fallback: string): string {
  if (!(error instanceof ApiRequestError)) return fallback;
  const message = error.status === 403 ? "This action was denied. Refresh your session and try again."
    : error.status === 409 ? "The request conflicts with a previous action. Try again."
    : error.status === 429 ? "Too many requests. Wait a moment and try again."
    : fallback;
  const reference = error.body?.correlation_id;
  return reference ? `${message} Reference ${reference}` : message;
}

export function WorkspaceSetup() {
  const [setup, setSetup] = useState<Setup>({ state: "loading" });
  const [reload, setReload] = useState(0);
  const [name, setName] = useState("");
  const [nameError, setNameError] = useState("");
  const [acknowledged, setAcknowledged] = useState(false);
  const [pending, setPending] = useState<Operation | null>(null);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const request = useRef<{ name: string; key: string } | null>(null);

  useEffect(() => {
    const cancel = new AbortController();
    async function load() {
      try {
        const session = await loadSession(cancel.signal);
        const page = await listWorkspaces(undefined, cancel.signal);
        if (!cancel.signal.aborted) setSetup({ state: "ready", session, page });
      } catch (failure) {
        if (cancel.signal.aborted) return;
        if (failure instanceof ApiRequestError && failure.status === 401) {
          setSetup({ state: "signed-out" });
        } else {
          setSetup({
            state: "error",
            message: errorText(failure, "Your workspace information could not be loaded."),
          });
        }
      }
    }
    void load();
    return () => cancel.abort();
  }, [reload]);

  if (setup.state === "loading") {
    return <StatePanel state="loading" title="Loading your workspaces" />;
  }
  if (setup.state === "signed-out") {
    return (
      <StatePanel state="unavailable" title="Sign in to access your workspaces">
        <Link href="/login" className={`mt-2 inline-block ${LINK}`}>Go to sign in</Link>
      </StatePanel>
    );
  }
  if (setup.state !== "ready") {
    return (
      <StatePanel state="error" title="Workspace setup unavailable" description={setup.message}>
        <Button
          variant="secondary"
          className="mt-3"
          onClick={() => {
            setSetup({ state: "loading" });
            setReload((attempt) => attempt + 1);
          }}
        >
          Try again
        </Button>
      </StatePanel>
    );
  }

  const { session, page } = setup;
  const disabled = pending !== null;

  async function perform(operation: Operation, fallback: string, task: () => Promise<void>) {
    if (disabled) return;
    setPending(operation);
    setNotice("");
    setError("");
    try {
      await task();
    } catch (failure) {
      if (failure instanceof ApiRequestError && failure.status === 401) {
        setSetup({ state: "signed-out" });
      } else {
        setError(errorText(failure, fallback));
      }
    } finally {
      setPending(null);
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed || trimmed.length > 120) {
      setNameError("Enter a workspace name between 1 and 120 characters.");
      return;
    }
    if (!acknowledged) return;
    if (request.current?.name !== trimmed) {
      request.current = { name: trimmed, key: crypto.randomUUID() };
    }
    const key = request.current.key;
    void perform("create", "The workspace could not be created. Try again.", async () => {
      const workspace = await createWorkspace(trimmed, session.csrf_token, key);
      setSetup({
        state: "ready",
        session,
        page: { ...page, items: [workspace, ...page.items.filter(({ id }) => id !== workspace.id)] },
      });
      request.current = null;
      setName("");
      setAcknowledged(false);
      setNotice(`Created ${workspace.name}.`);
    });
  }

  function loadMore() {
    if (!page.next_cursor) return;
    const cursor = page.next_cursor;
    void perform("more", "More workspaces could not be loaded. Try again.", async () => {
      const next = await listWorkspaces(cursor);
      const currentIds = new Set(page.items.map(({ id }) => id));
      setSetup({
        state: "ready",
        session,
        page: { ...next, items: [...page.items, ...next.items.filter(({ id }) => !currentIds.has(id))] },
      });
    });
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4">
        <p>Signed in as <strong>{session.display_name}</strong></p>
        <Button
          variant="secondary"
          disabled={disabled}
          onClick={() => void perform("sign-out", "Sign-out failed. Try again.", async () => {
            await endSession(session.csrf_token);
            setSetup({ state: "signed-out" });
          })}
        >
          {pending === "sign-out" ? "Signing out…" : "Sign out"}
        </Button>
      </div>
      {error && <StatePanel state="error" title="Action could not be completed" description={error} />}
      {notice && <StatePanel state="ready" title={notice} />}
      <Invitations csrf={session.csrf_token} onAccepted={async () => {
        const refreshed = await listWorkspaces();
        setSetup((current) => current.state === "ready" ? { ...current, page: refreshed } : current);
      }} />
      <section className="grid gap-4" aria-labelledby="workspace-list-heading">
        <h2 id="workspace-list-heading" className="text-xl font-semibold">Your workspaces</h2>
        {page.items.length ? (
          <>
            <ul className="divide-y divide-line border-y border-line">
              {page.items.map((workspace) => (
                <li key={workspace.id} className="py-3">
                  <p className="break-words font-medium">{workspace.name}</p>
                  <p className="text-sm text-muted">{workspace.my_roles.map((role) => role.replaceAll("_", " ")).join(", ")}</p>
                </li>
              ))}
            </ul>
            {page.next_cursor && (
              <Button variant="secondary" className="w-fit" disabled={disabled} onClick={loadMore}>
                {pending === "more" ? "Loading…" : "Load more"}
              </Button>
            )}
            <Link href="/dashboard" className={LINK}>Open command center</Link>
            {page.items.some(({ my_roles }) => my_roles.includes("owner") || my_roles.includes("admin")) && (
              <Link href="/admin" className={LINK}>Manage workspace members</Link>
            )}
          </>
        ) : (
          <StatePanel state="empty" title="No workspaces yet" description="Create a workspace to get started." />
        )}
      </section>
      <form className="grid gap-4 border-t border-line pt-6" onSubmit={submit}>
        <h2 className="text-xl font-semibold">Create a workspace</h2>
        <TextField
          label="Workspace name"
          name="name"
          maxLength={120}
          error={nameError}
          value={name}
          disabled={disabled}
          required
          onChange={(event) => {
            setName(event.target.value);
            setNameError("");
          }}
        />
        <label className="flex items-start gap-3">
          <input
            type="checkbox"
            className="mt-1 h-4 w-4 shrink-0 accent-primary"
            checked={acknowledged}
            disabled={disabled}
            required
            onChange={(event) => setAcknowledged(event.target.checked)}
          />
          <span>I understand that Vaidya AI is for research and educational use only.</span>
        </label>
        <Button type="submit" className="w-fit" disabled={disabled}>
          {pending === "create" ? "Creating workspace…" : "Create workspace"}
        </Button>
      </form>
    </>
  );
}
