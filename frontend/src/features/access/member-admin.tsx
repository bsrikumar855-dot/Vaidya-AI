"use client";

import { ApiRequestError } from "@vaidya/api-client";
import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { StatePanel } from "@/components/ui/state-panel";
import { TextField } from "@/components/ui/text-field";
import { actionError, inviteMember, listMembers, removeMember, roleLabel, ROLES, selectedRoles, updateMember, type Member, type Role } from "@/lib/membership-api";
import { listWorkspaces, loadSession, type WorkspaceSummary } from "@/lib/workspace-session";

const LINK = "w-fit text-link underline underline-offset-4";

function RoleChoices({ values, showOwner, disabled }: { values: Role[]; showOwner: boolean; disabled: boolean }) {
  return (
    <fieldset disabled={disabled} className="flex flex-wrap gap-3">
      <legend className="mb-1 text-sm font-medium">Roles</legend>
      {ROLES.filter((role) => showOwner || role !== "owner").map((role) => (
        <label key={role} className="flex items-center gap-1.5">
          <input type="checkbox" name="roles" value={role} defaultChecked={values.includes(role)} />
          {roleLabel(role)}
        </label>
      ))}
    </fieldset>
  );
}

function MemberList({ workspace, csrf }: { workspace: WorkspaceSummary; csrf: string }) {
  const [data, setData] = useState<Awaited<ReturnType<typeof listMembers>> | null>(null);
  const [failure, setFailure] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);
  const [reload, setReload] = useState(0);
  const request = useRef<{ input: string; key: string } | null>(null);
  const owner = workspace.my_roles.includes("owner");

  useEffect(() => {
    const abort = new AbortController();
    listMembers(workspace.id, undefined, abort.signal).then((page) => {
      if (!abort.signal.aborted) setData(page);
    }).catch((error: unknown) => {
      if (!abort.signal.aborted) setFailure(actionError(error, "Could not load members."));
    });
    return () => abort.abort();
  }, [workspace.id, reload]);

  async function run(work: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setFailure("");
    setNotice("");
    try {
      await work();
    } catch (error) {
      setFailure(actionError(error, "The membership change could not be completed."));
    } finally {
      setBusy(false);
    }
  }

  function refresh() {
    setData(null);
    setReload((value) => value + 1);
  }

  function invite(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const values = new FormData(form);
    const email = String(values.get("email") ?? "").trim();
    const roles = selectedRoles(values);
    if (!roles.length) {
      setFailure("Choose at least one role.");
      return;
    }
    const input = JSON.stringify({ email, roles });
    if (request.current?.input !== input) request.current = { input, key: crypto.randomUUID() };
    const key = request.current.key;
    void run(async () => {
      await inviteMember(workspace.id, email, roles, csrf, key);
      request.current = null;
      form.reset();
      setNotice("Invitation created. The recipient can accept it from workspace setup.");
      refresh();
    });
  }

  function edit(event: FormEvent<HTMLFormElement>, member: Member) {
    event.preventDefault();
    const roles = selectedRoles(new FormData(event.currentTarget));
    if (!roles.length) {
      setFailure("Choose at least one role.");
      return;
    }
    void run(async () => {
      await updateMember(workspace.id, member.user_id, roles, csrf);
      setNotice("Roles saved.");
      refresh();
    });
  }

  return (
    <section className="grid gap-5">
      <h2 className="text-xl font-semibold">{workspace.name} members</h2>
      {notice && <p role="status">{notice}</p>}
      {failure && <StatePanel state="error" title="Membership action unavailable" description={failure}>
        <Button variant="secondary" className="mt-2" onClick={() => { setFailure(""); refresh(); }}>Reload members</Button>
      </StatePanel>}
      {!data && !failure && <StatePanel state="loading" title="Loading members" />}
      {data?.items.length === 0 && <StatePanel state="empty" title="No members to display" />}
      {data && data.items.length > 0 && (
        <ul className="divide-y divide-line border-y border-line">
          {data.items.map((member) => (
            <li key={member.user_id} className="grid gap-2 py-3">
              <p className="break-all font-medium">{member.display_name}</p>
              <p className="text-sm text-muted">{member.status === "INVITED" ? "Pending invitation" : "Active member"} · {member.roles.map(roleLabel).join(", ")}</p>
              {(owner || !member.roles.includes("owner")) && (
                <details>
                  <summary className="w-fit cursor-pointer">Manage {member.status === "INVITED" ? "invitation" : "member"}</summary>
                  <form className="mt-3 grid gap-2" onSubmit={(event) => edit(event, member)}>
                    <RoleChoices values={member.roles} showOwner={owner} disabled={busy} />
                    <Button type="submit" variant="secondary" className="w-fit" disabled={busy}>Save roles</Button>
                  </form>
                  <details className="mt-3">
                    <summary className="w-fit cursor-pointer">{member.status === "INVITED" ? "Revoke invitation" : "Remove member"}</summary>
                    <Button variant="secondary" className="mt-2" disabled={busy} onClick={() => void run(async () => {
                      await removeMember(workspace.id, member.user_id, csrf);
                      setNotice(member.status === "INVITED" ? "Invitation revoked." : "Member removed.");
                      refresh();
                    })}>Confirm {member.status === "INVITED" ? "revocation" : "removal"}</Button>
                  </details>
                </details>
              )}
            </li>
          ))}
        </ul>
      )}
      {data?.next_cursor && <Button variant="secondary" className="w-fit" disabled={busy} onClick={() => void run(async () => {
        const next = await listMembers(workspace.id, data.next_cursor ?? undefined);
        const visible = new Set(data.items.map((member) => member.user_id));
        setData({ items: [...data.items, ...next.items.filter((member) => !visible.has(member.user_id))], next_cursor: next.next_cursor });
      })}>Load more members</Button>}
      <form className="grid max-w-xl gap-3 border-t border-line pt-5" onSubmit={invite}>
        <h3 className="text-lg font-semibold">Invite a member</h3>
        <TextField label="Recipient email" name="email" type="email" maxLength={320} required disabled={busy} />
        <RoleChoices values={["viewer"]} showOwner={owner} disabled={busy} />
        <Button type="submit" className="w-fit" disabled={busy || !data}>Create invitation</Button>
      </form>
    </section>
  );
}

export function MemberAdmin() {
  const [state, setState] = useState<
    { workspaces: WorkspaceSummary[]; csrf: string } | { error: string; signedOut: boolean } | null
  >(null);
  const [selected, setSelected] = useState("");
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    async function load() {
      try {
        const session = await loadSession(abort.signal);
        const workspaces: WorkspaceSummary[] = [];
        let cursor: string | undefined;
        do {
          const response = await listWorkspaces(cursor, abort.signal);
          workspaces.push(...response.items.filter(({ my_roles }) => my_roles.some((role) => role === "owner" || role === "admin")));
          cursor = response.next_cursor ?? undefined;
        } while (cursor);
        if (!abort.signal.aborted) setState({ workspaces, csrf: session.csrf_token });
      } catch (error) {
        if (!abort.signal.aborted) setState({
          error: actionError(error, "Workspace administration could not be loaded."),
          signedOut: error instanceof ApiRequestError && error.status === 401,
        });
      }
    }
    void load();
    return () => abort.abort();
  }, [reload]);

  if (!state) return <StatePanel state="loading" title="Loading workspace administration" />;
  if ("error" in state) return (
    <StatePanel state="unavailable" title={state.signedOut ? "Sign in to administer a workspace" : "Workspace administration unavailable"} description={state.error}>
      {state.signedOut ? <Link className={LINK} href="/login">Go to sign in</Link>
        : <Button variant="secondary" onClick={() => { setState(null); setReload((value) => value + 1); }}>Try again</Button>}
    </StatePanel>
  );
  const workspace = state.workspaces.find(({ id }) => id === selected) ?? state.workspaces[0];
  if (!workspace) return <StatePanel state="empty" title="No workspaces to administer" description="Workspace owners and administrators can manage members here." />;
  return (
    <div className="grid max-w-4xl gap-6">
      <div className="grid w-fit gap-1">
        <label htmlFor="admin-workspace">Workspace</label>
        <select id="admin-workspace" className="rounded-md border border-control bg-surface px-3 py-2" value={workspace.id} onChange={(event) => setSelected(event.target.value)}>
          {state.workspaces.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
        </select>
      </div>
      <MemberList key={workspace.id} workspace={workspace} csrf={state.csrf} />
    </div>
  );
}
