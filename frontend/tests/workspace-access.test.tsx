import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { Invitations } from "@/features/access/invitations";
import { MemberAdmin } from "@/features/access/member-admin";
import { CaseAccessEditor } from "@/features/access/case-access-editor";
import { forwardAuthRequest } from "@/lib/auth-proxy";

const workspace = "5013ccb7-5894-408f-9523-c42161600bd5";
const record = "86fc6fa4-3deb-414e-8c43-29e8aa7eb398";
const member = "61559dbf-76af-4894-b491-694d039c5cd5";
const invite = "af1afabf-d725-4169-9075-5bd9d15b7f48";
const prefix = `/api/v1/workspaces/${workspace}`;
const active = { user_id: member, display_name: "Synthetic Researcher", roles: ["researcher"], status: "ACTIVE" };
const page = (items: unknown[]) => Response.json({ items, next_cursor: null });

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("only adds the approved access operations to the browser proxy and forwards the ETag", async () => {
  vi.stubEnv("BACKEND_INTERNAL_URL", "http://backend:8000");
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 200, headers: { etag: '"3"' } }));
  vi.stubGlobal("fetch", fetcher);
  const address = `http://localhost:3000${prefix}/cases/${record}/access`;
  const rejected = await forwardAuthRequest(new Request(address, { method: "DELETE" }));
  expect(rejected.status).toBe(404);
  const response = await forwardAuthRequest(new Request(address, {
    method: "PUT", headers: { "If-Match": '"2"', "x-csrf-token": "test-csrf" },
    body: JSON.stringify({ restricted: true, user_ids: [member] }),
  }));
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(new Headers(fetcher.mock.calls[0]?.[1]?.headers).get("if-match")).toBe('"2"');
  expect(response.headers.get("etag")).toBe('"3"');
});

it("accepts an invitation with CSRF and refreshes the recipient workspace list", async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(page([{ id: invite, workspace_name: "Synthetic workspace", roles: ["viewer"] }]))
    .mockResolvedValueOnce(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetcher);
  const refreshed = vi.fn().mockResolvedValue(undefined);
  render(<Invitations csrf="test-csrf" onAccepted={refreshed} />);
  fireEvent.click(await screen.findByRole("button", { name: "Accept invitation" }));
  expect(await screen.findByText("Invitation accepted.")).toBeTruthy();
  expect(refreshed).toHaveBeenCalledOnce();
  expect(fetcher.mock.calls[1]?.[0]).toBe(`/api/v1/auth/invitations/${invite}/accept`);
  expect(new Headers(fetcher.mock.calls[1]?.[1]?.headers).get("x-csrf-token")).toBe("test-csrf");
});

it("lets an owner create an invitation from the workspace administration page", async () => {
  const pending = { user_id: invite, display_name: "recipient@example.test", roles: ["viewer"], status: "INVITED" };
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({
      user_id: member, display_name: "Owner", csrf_token: "test-csrf", expires_at: "2030-01-01T00:00:00Z", memberships: [],
    }))
    .mockResolvedValueOnce(page([{ id: workspace, name: "Synthetic workspace", my_roles: ["owner"] }]))
    .mockResolvedValueOnce(page([active]))
    .mockResolvedValueOnce(Response.json(pending, { status: 201 }))
    .mockResolvedValueOnce(page([pending, active]));
  vi.stubGlobal("fetch", fetcher);
  render(<MemberAdmin />);
  await screen.findByText(active.display_name);
  fireEvent.change(screen.getByRole("textbox", { name: /Recipient email/i }), { target: { value: pending.display_name } });
  fireEvent.click(screen.getByRole("button", { name: "Create invitation" }));
  expect(await screen.findByText(pending.display_name)).toBeTruthy();
  expect(JSON.parse(String(fetcher.mock.calls[3]?.[1]?.body))).toEqual({ email: pending.display_name, roles: ["viewer"] });
  expect(new Headers(fetcher.mock.calls[3]?.[1]?.headers).has("idempotency-key")).toBe(true);
});

it("saves a selected list of members using the current case ETag", async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ restricted: false, user_ids: [] }, { headers: { etag: '"2"' } }))
    .mockResolvedValueOnce(page([active]))
    .mockResolvedValueOnce(Response.json({ restricted: true, user_ids: [member] }, { headers: { etag: '"3"' } }));
  vi.stubGlobal("fetch", fetcher);
  const changed = vi.fn();
  render(<CaseAccessEditor workspace={workspace} id={record} csrf="test-csrf" disabled={false} onVersion={changed} />);
  const details = screen.getByText("Manage case access").closest("details")!;
  details.open = true;
  fireEvent(details, new Event("toggle"));
  fireEvent.click(await screen.findByLabelText("Restrict this case to selected workspace members"));
  fireEvent.click(within(details).getByLabelText(active.display_name));
  fireEvent.click(within(details).getByRole("button", { name: "Save access" }));
  expect(await screen.findByText("Case access saved.")).toBeTruthy();
  expect(new Headers(fetcher.mock.calls[2]?.[1]?.headers).get("if-match")).toBe('"2"');
  expect(JSON.parse(String(fetcher.mock.calls[2]?.[1]?.body))).toEqual({ restricted: true, user_ids: [member] });
  expect(changed).toHaveBeenCalledWith('"3"');
});
