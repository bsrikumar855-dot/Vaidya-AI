import { describe, expect, it, vi } from "vitest";
import { ApiRequestError, createApiClient } from "../src";

const respond = (status: number, body: string) =>
  vi.fn<typeof fetch>(async () => new Response(body, { status }));
const client = (fetch: typeof globalThis.fetch) =>
  createApiClient({ baseUrl: "http://api.test/", fetch });

describe("api client", () => {
  it("requests the versioned path and forwards the abort signal", async () => {
    const fetch = respond(200, '{"status":"ok"}');
    const { signal } = new AbortController();
    await expect(client(fetch).live({ signal })).resolves.toEqual({ status: "ok" });
    expect(fetch).toHaveBeenCalledWith(
      "http://api.test/api/v1/health/live",
      expect.objectContaining({ signal }),
    );
  });

  it.each([
    [200, "ready"],
    [503, "not_ready"],
  ])("returns the readiness body for HTTP %i", async (status, value) => {
    const body = { status: value, checks: [] };
    await expect(client(respond(status, JSON.stringify(body))).ready()).resolves.toEqual(body);
  });

  it("does not mistake a proxy 503 for a readiness answer", async () => {
    await expect(client(respond(503, "<html>")).ready()).rejects.toMatchObject({
      status: 503,
      body: null,
    });
  });

  it("surfaces the structured API error", async () => {
    const error = { code: "INTERNAL_ERROR", message: "failed", correlation_id: "x", details: {} };
    const call = client(respond(500, JSON.stringify({ error }))).capabilities();
    await expect(call).rejects.toBeInstanceOf(ApiRequestError);
    await expect(call).rejects.toMatchObject({ status: 500, body: error });
  });

  it("rejects a 200 response with the wrong shape", async () => {
    await expect(client(respond(200, "{}")).capabilities()).rejects.toBeInstanceOf(ApiRequestError);
  });
});
