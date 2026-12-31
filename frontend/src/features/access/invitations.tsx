"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { acceptInvitation, actionError, listInvitations, roleLabel, type Invitation } from "@/lib/membership-api";

export function Invitations({ csrf, onAccepted }: { csrf: string; onAccepted: () => Promise<void> }) {
  const [items, setItems] = useState<Invitation[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    listInvitations(undefined, abort.signal).then((page) => {
      if (!abort.signal.aborted) {
        setItems(page.items);
        setNextCursor(page.next_cursor);
      }
    }).catch((failure: unknown) => {
      if (!abort.signal.aborted) setError(actionError(failure, "Workspace invitations could not be loaded."));
    }).finally(() => {
      if (!abort.signal.aborted) setLoading(false);
    });
    return () => abort.abort();
  }, [reload]);

  async function accept(id: string) {
    if (busy) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await acceptInvitation(id, csrf);
      setItems((current) => current.filter((item) => item.id !== id));
      setNotice("Invitation accepted.");
      await onAccepted();
    } catch (failure) {
      setError(actionError(failure, "Could not complete the invitation request."));
    } finally {
      setBusy(false);
    }
  }

  async function more(cursor: string) {
    setBusy(true);
    setError("");
    try {
      const page = await listInvitations(cursor);
      setItems((current) => [...current, ...page.items]);
      setNextCursor(page.next_cursor);
    } catch (failure) {
      setError(actionError(failure, "Could not load more invitations."));
    } finally {
      setBusy(false);
    }
  }

  if (loading || (!items.length && !nextCursor && !error && !notice)) return null;
  return (
    <section className="grid gap-3" aria-labelledby="workspace-invitations">
      <h2 id="workspace-invitations" className="text-xl font-semibold">Workspace invitations</h2>
      {notice && <p role="status">{notice}</p>}
      {error && <StatePanel state="error" title="Invitation request failed" description={error}>
        <Button variant="secondary" className="mt-2" onClick={() => { setError(""); setReload((value) => value + 1); }}>Reload invitations</Button>
      </StatePanel>}
      {items.length > 0 && <ul className="divide-y divide-line border-y border-line">
        {items.map((item) => (
          <li key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
            <div>
              <p className="break-words font-medium">{item.workspace_name}</p>
              <p className="text-sm text-muted">{item.roles.map(roleLabel).join(", ")}</p>
            </div>
            <Button variant="secondary" disabled={busy} onClick={() => void accept(item.id)}>Accept invitation</Button>
          </li>
        ))}
      </ul>}
      {nextCursor && <Button variant="secondary" className="w-fit" disabled={busy} onClick={() => void more(nextCursor)}>Load more invitations</Button>}
    </section>
  );
}
