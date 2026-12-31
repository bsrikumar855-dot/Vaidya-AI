import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { CaseDetail } from "@/features/cases/case-detail";
import { CaseDirectory } from "@/features/cases/case-directory";
import { forwardAuthRequest } from "@/lib/auth-proxy";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

const workspaceId = "30e94cd9-772a-4789-ab3d-d016c309e232";
const caseId = "3098c132-520b-447b-884c-af79ad62cc71";
const path = `/api/v1/workspaces/${workspaceId}/cases/${caseId}`;
const caseFixture = {
  id: caseId,
  workspace_id: workspaceId,
  title: "Synthetic case",
  subject_pseudonym: "synthetic-subject",
  status: "OPEN",
  data_classification: "SYNTHETIC",
  version: 1,
  updated_at: "2030-01-01T00:00:00Z",
};
const session = {
  user_id: "test-user",
  display_name: "Synthetic researcher",
  expires_at: "2030-01-01T00:00:00Z",
  csrf_token: "test-csrf",
  memberships: [{ workspace_id: workspaceId, roles: ["owner"] }],
};

describe("case actions", () => {
  it("requires confirmation before queuing erasure and explains backup retention", async () => {
    const api = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(session))
      .mockResolvedValueOnce(Response.json(caseFixture, { headers: { ETag: '"1"' } }))
      .mockResolvedValueOnce(Response.json(false))
      .mockResolvedValueOnce(new Response(null, { status: 202 }));
    vi.stubGlobal("fetch", api);
    render(<CaseDetail id={caseId} workspace={workspaceId} />);
    const retention = await screen.findByText("Retention and legal hold");
    fireEvent(retention.parentElement!, new Event("toggle"));
    retention.parentElement!.setAttribute("open", "");
    expect(await screen.findByText("No legal hold is active.")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Erase case" }));
    expect(await screen.findByText(/Erased content may remain in backups/)).toBeTruthy();
    expect(api).toHaveBeenCalledTimes(3);
    fireEvent.click(screen.getByRole("button", { name: "Confirm case erasure" }));
    expect(await screen.findByText(/Case erasure requested/)).toBeTruthy();
    expect(screen.queryByText(caseFixture.title)).toBeNull();
    expect(api.mock.calls[3]?.[0]).toBe(path);
    expect(api.mock.calls[3]?.[1]?.method).toBe("DELETE");
    expect(new Headers(api.mock.calls[3]?.[1]?.headers).get("x-csrf-token")).toBe("test-csrf");
  });

  it("creates a case in the selected workspace and links to its scoped detail", async () => {
    const api = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(session))
      .mockResolvedValueOnce(Response.json({
        items: [{ id: workspaceId, name: "Synthetic workspace", my_roles: ["owner"] }],
        next_cursor: null,
      }))
      .mockResolvedValueOnce(Response.json({ items: [], next_cursor: null }))
      .mockResolvedValueOnce(Response.json(caseFixture, { status: 201 }));
    vi.stubGlobal("fetch", api);
    render(<CaseDirectory />);
    expect(await screen.findByText("No cases yet")).toBeTruthy();
    fireEvent.change(screen.getByRole("textbox", { name: /Case title/i }), { target: { value: caseFixture.title } });
    fireEvent.change(screen.getByRole("textbox", { name: /Subject pseudonym/i }), { target: { value: caseFixture.subject_pseudonym } });
    fireEvent.change(screen.getByRole("combobox", { name: "Data classification" }), { target: { value: "SYNTHETIC" } });
    fireEvent.click(screen.getByRole("button", { name: "Create case" }));
    const link = await screen.findByRole("link", { name: caseFixture.title });
    expect(link.getAttribute("href")).toBe(`/cases/${caseId}?workspace=${workspaceId}`);
    const [url, init] = api.mock.calls[3]!;
    expect(url).toBe(`/api/v1/workspaces/${workspaceId}/cases`);
    expect(new Headers(init?.headers).get("x-csrf-token")).toBe("test-csrf");
    expect(new Headers(init?.headers).get("idempotency-key")).toBeTruthy();
  });

  it("uses the current server ETag for editing and archiving", async () => {
    const api = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(session))
      .mockResolvedValueOnce(Response.json(caseFixture, { headers: { ETag: '"1"' } }))
      .mockResolvedValueOnce(Response.json(
        { ...caseFixture, title: "Updated synthetic case", version: 2 },
        { headers: { ETag: '"2"' } },
      ))
      .mockResolvedValueOnce(Response.json(
        { ...caseFixture, title: "Updated synthetic case", version: 3, status: "ARCHIVED" },
        { headers: { ETag: '"3"' } },
      ));
    vi.stubGlobal("fetch", api);
    render(<CaseDetail id={caseId} workspace={workspaceId} />);
    fireEvent.change(await screen.findByRole("textbox", { name: /Case title/i }), {
      target: { value: "Updated synthetic case" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByText("Changes saved.")).toBeTruthy();
    fireEvent.click(screen.getByText("Archive case"));
    fireEvent.click(screen.getByRole("button", { name: "Confirm archive" }));
    expect(await screen.findByText("Case archived.")).toBeTruthy();
    expect(new Headers(api.mock.calls[2]?.[1]?.headers).get("if-match")).toBe('"1"');
    expect(api.mock.calls[3]?.[0]).toBe(`${path}/archive`);
    expect(new Headers(api.mock.calls[3]?.[1]?.headers).get("if-match")).toBe('"2"');
    expect(screen.queryByRole("button", { name: "Save changes" })).toBeNull();
    api.mockResolvedValueOnce(Response.json({ ...caseFixture, version: 4 }, { headers: { ETag: '"4"' } }));
    fireEvent.click(screen.getByText("Restore case"));
    fireEvent.click(screen.getByRole("button", { name: "Restore as open" }));
    expect(await screen.findByText("Case restored as open.")).toBeTruthy();
    expect(api.mock.calls[4]?.[0]).toBe(`${path}/restore`);
    expect(api.mock.calls[4]?.[1]?.method).toBe("POST");
    expect(new Headers(api.mock.calls[4]?.[1]?.headers).get("if-match")).toBe('"3"');
    expect(screen.getByRole("button", { name: "Save changes" })).toBeTruthy();
  });

  it("searches outside the loaded page and retains the applied filters on pagination", async () => {
    const match = { ...caseFixture, id: "match-1", title: "Synthetic target", status: "CLOSED" };
    const next = { ...match, id: "match-2", title: "Second target" };
    const api = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json(session))
      .mockResolvedValueOnce(Response.json({
        items: [{ id: workspaceId, name: "Synthetic workspace", my_roles: ["viewer"] }], next_cursor: null,
      }))
      .mockResolvedValueOnce(Response.json({ items: [caseFixture], next_cursor: "unfiltered" }))
      .mockResolvedValueOnce(Response.json({ items: [match], next_cursor: "filtered" }))
      .mockResolvedValueOnce(Response.json({ items: [next], next_cursor: null }))
      .mockResolvedValueOnce(Response.json({ items: [], next_cursor: null }));
    vi.stubGlobal("fetch", api);
    render(<CaseDirectory />);
    expect(await screen.findByRole("link", { name: caseFixture.title })).toBeTruthy();

    const search = screen.getByRole("searchbox", { name: "Search cases" });
    fireEvent.change(search, { target: { value: "  target%  " } });
    fireEvent.change(screen.getByRole("combobox", { name: "Status" }), { target: { value: "CLOSED" } });
    fireEvent.click(screen.getByRole("button", { name: /^Search$/ }));
    expect(await screen.findByRole("link", { name: match.title })).toBeTruthy();
    expect(screen.queryByRole("link", { name: caseFixture.title })).toBeNull();
    expect(api.mock.calls[3]?.[0]).toBe(`/api/v1/workspaces/${workspaceId}/cases?include_archived=false&q=target%25&status=CLOSED`);

    fireEvent.change(search, { target: { value: "different draft" } });
    fireEvent.click(screen.getByRole("button", { name: "Load more cases" }));
    expect(await screen.findByRole("link", { name: next.title })).toBeTruthy();
    expect(api.mock.calls[4]?.[0]).toBe(`/api/v1/workspaces/${workspaceId}/cases?include_archived=false&q=target%25&status=CLOSED&cursor=filtered`);
    fireEvent.click(screen.getByRole("button", { name: /^Search$/ }));
    expect(await screen.findByText("No cases match")).toBeTruthy();
    expect(screen.getByRole("searchbox", { name: "Search cases" })).toBeTruthy();
  });

  it("passes through the case version and refuses unknown subresources", async () => {
    vi.stubEnv("BACKEND_INTERNAL_URL", "http://backend:8000");
    const api = vi.fn<typeof fetch>().mockResolvedValueOnce(
      Response.json(caseFixture, { headers: { ETag: '"2"' } }),
    );
    vi.stubGlobal("fetch", api);
    const request = new Request(`https://example.test${path}`, {
      method: "PATCH",
      headers: { "if-match": '"1"', "content-type": "application/json", "x-csrf-token": "test-csrf" },
      body: '{"title":"Updated"}',
    });
    const result = await forwardAuthRequest(request);
    expect(result.headers.get("etag")).toBe('"2"');
    expect(new Headers(api.mock.calls[0]?.[1]?.headers).get("if-match")).toBe('"1"');
    expect((await forwardAuthRequest(new Request(`https://example.test${path}/arbitrary`))).status).toBe(404);
    expect(api).toHaveBeenCalledTimes(1);
  });
});
