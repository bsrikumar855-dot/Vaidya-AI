"use client";

import { useEffect, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { actionError, getCaseAccess, listMembers, saveCaseAccess, type Member } from "@/lib/membership-api";

type Access = Awaited<ReturnType<typeof getCaseAccess>>;

function AccessForm({ workspace, id, csrf, disabled, onVersion }: {
  workspace: string; id: string; csrf: string; disabled: boolean; onVersion: (etag: string) => void;
}) {
  const [model, setModel] = useState<{ record: Access; members: Member[] } | null>(null);
  const [restricted, setRestricted] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const record = await getCaseAccess(workspace, id, abort.signal);
        const members: Member[] = [];
        let cursor: string | undefined;
        do {
          const page = await listMembers(workspace, cursor, abort.signal);
          members.push(...page.items.filter((member) => member.status === "ACTIVE"));
          cursor = page.next_cursor ?? undefined;
        } while (cursor);
        if (!abort.signal.aborted) {
          setRestricted(record.access.restricted);
          setSelected(record.access.user_ids);
          setModel({ record, members });
        }
      } catch (failure) {
        if (!abort.signal.aborted) setError(actionError(failure, "Case access could not be loaded."));
      }
    }
    void load();
    return () => abort.abort();
  }, [workspace, id, reload]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!model || busy || disabled) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const record = await saveCaseAccess(workspace, id, { restricted, user_ids: restricted ? selected : [] }, csrf, model.record.etag);
      setModel({ ...model, record });
      setSelected(record.access.user_ids);
      onVersion(record.etag);
      setNotice("Case access saved.");
    } catch (failure) {
      setError(actionError(failure, "Case access could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  const unavailable = busy || disabled;
  return (
    <div className="mt-4 grid gap-3">
      {notice && <p role="status">{notice}</p>}
      {error && <StatePanel state="error" title="Case access request failed" description={error}>
        <Button variant="secondary" className="mt-2" disabled={unavailable} onClick={() => {
          setModel(null); setError(""); setNotice(""); setReload((value) => value + 1);
        }}>Reload access list</Button>
      </StatePanel>}
      {!model && !error && <StatePanel state="loading" title="Loading case access" />}
      {model && (
        <form className="grid gap-3" onSubmit={(event) => void save(event)}>
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={restricted} disabled={unavailable} onChange={(event) => setRestricted(event.target.checked)} />
            Restrict this case to selected workspace members
          </label>
          {restricted && <fieldset className="grid gap-2" disabled={unavailable}>
            <legend className="text-sm font-medium">Members with access</legend>
            <p className="text-sm text-muted">Workspace owners and administrators can access a restricted case through an audited override.</p>
            {model.members.map((member) => (
              <label key={member.user_id} className="flex items-center gap-2">
                <input type="checkbox" checked={selected.includes(member.user_id)}
                  onChange={(event) => setSelected(event.target.checked
                    ? [...selected, member.user_id] : selected.filter((id) => id !== member.user_id))} />
                {member.display_name}
              </label>
            ))}
          </fieldset>}
          <Button type="submit" variant="secondary" className="w-fit" disabled={unavailable}>Save access</Button>
        </form>
      )}
    </div>
  );
}

export function CaseAccessEditor(props: Parameters<typeof AccessForm>[0]) {
  const [open, setOpen] = useState(false);
  return (
    <details className="border-t border-line pt-4" onToggle={(event) => setOpen(event.currentTarget.open)}>
      <summary className="w-fit cursor-pointer font-medium">Manage case access</summary>
      {open && <AccessForm {...props} />}
    </details>
  );
}
