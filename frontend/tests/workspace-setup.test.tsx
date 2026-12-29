import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { WorkspaceSetup } from "@/app/(auth)/onboarding/workspace-setup";
import { forwardAuthRequest } from "@/lib/auth-proxy";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

const site = "http://localhost:3000";

describe("same-origin workspace gateway", () => {
  it("forwards trusted callback cookies and an OIDC redirect without following it", async () => {
    vi.stubEnv("BACKEND_INTERNAL_URL", "http://backend:8000");
    const headers = new Headers({ location: `${site}/onboarding` });
    headers.append("set-cookie", "vaidya_session=synthetic; Path=/; HttpOnly; Secure");
    headers.append("set-cookie", "vaidya_oidc_state=; Path=/api/v1/auth/callback; Max-Age=0");
    const backend = vi.fn<typeof fetch>().mockResolvedValue(new Response(null, { status: 303, headers }));
    vi.stubGlobal("fetch", backend);

    const response = await forwardAuthRequest(new Request(`${site}/api/v1/auth/callback?state=example`, {
      headers: { cookie: "vaidya_oidc_state=example; theme=dark", authorization: "synthetic" },
    }));

    const [url, init] = backend.mock.calls[0]!;
    expect(url).toBe("http://backend:8000/api/v1/auth/callback?state=example");
    expect(init?.redirect).toBe("manual");
    expect(new Headers(init?.headers).get("cookie")).toBe("vaidya_oidc_state=example");
    expect(new Headers(init?.headers).has("authorization")).toBe(false);
    expect(response.status).toBe(303);
    expect(response.headers.get("location")).toBe(`${site}/onboarding`);
    expect(response.headers.getSetCookie()).toHaveLength(2);
    expect(response.headers.get("cache-control")).toBe("no-store");
  });

  it("refuses paths outside the allowlist and oversized workspace requests", async () => {
    const backend = vi.fn();
    vi.stubGlobal("fetch", backend);
    expect((await forwardAuthRequest(new Request(`${site}/api/v1/internal`))).status).toBe(404);
    expect((await forwardAuthRequest(new Request(`${site}/api/v1/workspaces`, {
      method: "POST",
      body: "x".repeat(4097),
    }))).status).toBe(413);
    expect(backend).not.toHaveBeenCalled();
  });

  it("returns to the sign-in screen when the service is unreachable", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("unreachable")));
    const response = await forwardAuthRequest(new Request(`${site}/api/v1/auth/login`));
    expect(response.status).toBe(303);
    expect(response.headers.get("location")).toMatch(/^\/login\?error=unavailable&reference=/);
  });
});

describe("workspace setup", () => {
  it("offers sign-in when there is no session", async () => {
    const api = vi.fn().mockResolvedValue(new Response(null, { status: 401 }));
    vi.stubGlobal("fetch", api);
    render(<WorkspaceSetup />);
    expect((await screen.findByRole("link", { name: "Go to sign in" })).getAttribute("href")).toBe("/login");
    expect(api).toHaveBeenCalledTimes(1);
  });

  it("lists real workspace responses and reuses the key when retrying creation", async () => {
    const api = vi.fn<typeof fetch>()
      .mockResolvedValueOnce(Response.json({
        user_id: "fixture-user",
        display_name: "Synthetic researcher",
        expires_at: "2030-01-01T00:00:00Z",
        csrf_token: "test-csrf",
        memberships: [],
      }))
      .mockResolvedValueOnce(Response.json({ items: [], next_cursor: null }))
      .mockResolvedValueOnce(Response.json({ items: [], next_cursor: null }))
      .mockResolvedValueOnce(new Response(null, { status: 503 }))
      .mockResolvedValueOnce(Response.json({ id: "fixture-workspace", name: "Synthetic workspace", my_roles: ["owner"] }, { status: 201 }))
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    vi.stubGlobal("fetch", api);
    render(<WorkspaceSetup />);
    expect(await screen.findByText("No workspaces yet")).toBeTruthy();

    fireEvent.change(screen.getByRole("textbox", { name: /Workspace name/i }), {
      target: { value: "Synthetic workspace" },
    });
    fireEvent.click(screen.getByRole("checkbox", { name: /research and educational use only/i }));
    fireEvent.click(screen.getByRole("button", { name: "Create workspace" }));
    expect(await screen.findByRole("alert")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Create workspace" }));
    expect(await screen.findByText("Created Synthetic workspace.")).toBeTruthy();
    expect(screen.getByText("owner")).toBeTruthy();

    const requests = api.mock.calls.filter(([, init]) => init?.method === "POST");
    const first = new Headers(requests[0]?.[1]?.headers);
    const retry = new Headers(requests[1]?.[1]?.headers);
    expect(first.get("idempotency-key")).toMatch(/^[a-f0-9-]{36}$/);
    expect(retry.get("idempotency-key")).toBe(first.get("idempotency-key"));
    expect(retry.get("x-csrf-token")).toBe("test-csrf");
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
    expect(await screen.findByRole("link", { name: "Go to sign in" })).toBeTruthy();
    expect(api.mock.calls.at(-1)?.[1]?.method).toBe("DELETE");
  });
});
