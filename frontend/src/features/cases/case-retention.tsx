"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { actionError } from "@/lib/membership-api";
import { callWorkspaceApi, parseWorkspaceResponse } from "@/lib/workspace-session";

export const BACKUP_NOTICE = "Erased content may remain in backups until they expire.";

type Props = {
  workspace: string;
  caseId: string;
  csrf: string;
  owner: boolean;
  pending?: boolean;
  onErasure: () => void;
};

export function CaseRetention({ workspace, caseId, csrf, owner, pending = false, onErasure }: Props) {
  const path = `/workspaces/${encodeURIComponent(workspace)}/cases/${encodeURIComponent(caseId)}`;
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!open) return;
    const abort = new AbortController();
    callWorkspaceApi(`${path}/legal-hold`, { signal: abort.signal })
      .then((response) => parseWorkspaceResponse(response, (value): value is boolean => typeof value === "boolean"))
      .then((hold) => { if (!abort.signal.aborted) setActive(hold); })
      .catch((failure: unknown) => {
        if (!abort.signal.aborted) setError(actionError(failure, "The legal hold status could not be loaded."));
      });
    return () => abort.abort();
  }, [open, path]);

  async function change(action: "hold" | "release" | "erase") {
    setBusy(true);
    setError("");
    try {
      await callWorkspaceApi(action === "erase" ? path : `${path}/legal-hold`, {
        method: action === "hold" ? "PUT" : "DELETE",
        headers: { "x-csrf-token": csrf },
      });
      if (action === "erase") onErasure();
      else setActive(action === "hold");
    } catch (failure) {
      setError(actionError(failure, "The retention action failed."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <details className="border-t border-line pt-4" onToggle={(event) => {
      setOpen(event.currentTarget.open);
      setActive(null);
      setError("");
      setConfirming(false);
    }}>
      <summary className="w-fit cursor-pointer font-medium">Retention and legal hold</summary>
      {open && <div className="mt-3 grid justify-items-start gap-3">
        {error && <p role="alert">{error}</p>}
        <p role="status">{active === null
          ? (error ? "Legal hold status unavailable." : "Checking legal hold…")
          : (active ? "A legal hold protects this case." : "No legal hold is active.")}</p>
        {owner && active !== null && <Button variant="secondary" disabled={busy} onClick={() => {
          setConfirming(false);
          void change(active ? "release" : "hold");
        }}>{active ? "Release legal hold" : "Place legal hold"}</Button>}
        {!pending && active === false && (confirming ? <>
          <p>Erasure hides the case and its artifacts immediately and queues permanent deletion. {BACKUP_NOTICE}</p>
          <div className="flex flex-wrap gap-2">
            <Button disabled={busy} onClick={() => void change("erase")}>Confirm case erasure</Button>
            <Button variant="secondary" disabled={busy} onClick={() => setConfirming(false)}>Cancel</Button>
          </div>
        </> : <Button variant="secondary" disabled={busy} onClick={() => setConfirming(true)}>Erase case</Button>)}
      </div>}
    </details>
  );
}
