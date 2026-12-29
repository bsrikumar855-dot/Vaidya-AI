import { expect, it, vi } from "vitest";
import { createPlatformClient } from "../src";

const workspace = "11111111-1111-4111-8111-111111111111";
const caseId = "22222222-2222-4222-8222-222222222222";

it("sends typed case writes with authorization and replay headers", async () => {
  const body = {
    title: "Synthetic case",
    subject_pseudonym: "fixture",
    data_classification: "SYNTHETIC",
  } as const;
  const fetch = vi.fn<typeof globalThis.fetch>(async (input) => {
    const request = new Request(input);
    expect(request.url).toBe(`https://platform.test/api/v1/workspaces/${workspace}/cases`);
    expect(request.headers.get("X-CSRF-Token")).toBe("fixture");
    expect(request.headers.get("Idempotency-Key")).toBe("fixture-case");
    expect(request.credentials).toBe("same-origin");
    expect(await request.json()).toEqual(body);
    return Response.json({ id: caseId, ...body }, { status: 201, headers: { ETag: '"1"' } });
  });
  const client = createPlatformClient({ baseUrl: "https://platform.test", fetch });
  const result = await client.POST("/api/v1/workspaces/{workspace_id}/cases", {
    params: { path: { workspace_id: workspace }, header: {
      "X-CSRF-Token": "fixture", "idempotency-key": "fixture-case",
    } },
    body,
  });
  expect(result.data?.id).toBe(caseId);
  expect(result.response.headers.get("ETag")).toBe('"1"');
});

it("reads an artifact attachment as a binary value", async () => {
  const bytes = Uint8Array.of(0, 128, 255);
  const client = createPlatformClient({
    baseUrl: "https://platform.test",
    fetch: async () => new Response(bytes, { headers: { "Content-Type": "application/octet-stream" } }),
  });
  const result = await client.GET("/api/v1/workspaces/{workspace_id}/artifacts/{artifact_id}/content", {
    params: { path: { workspace_id: workspace, artifact_id: caseId } },
    parseAs: "blob",
  });
  expect(result.data).toBeInstanceOf(Blob);
  if (!result.data) throw new Error("Expected an artifact attachment.");
  expect(new Uint8Array(await result.data.arrayBuffer())).toEqual(bytes);
});
