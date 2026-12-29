import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { CaseArtifacts } from "@/features/cases/case-artifacts";
import { forwardAuthRequest } from "@/lib/auth-proxy";

const workspace = "5013ccb7-5894-408f-9523-c42161600bd5";
const caseId = "86fc6fa4-3deb-414e-8c43-29e8aa7eb398";
const artifactId = "61559dbf-76af-4894-b491-694d039c5cd5";
const casePath = `/api/v1/workspaces/${workspace}/cases/${caseId}/artifacts`;
const downloadPath = `/api/v1/workspaces/${workspace}/artifacts/${artifactId}/content`;

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("streams upload bytes unchanged through the authenticated gateway", async () => {
  const bytes = Uint8Array.of(0, 255, 240, 65, 13, 10);
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async (_url, init) => {
    expect(new Headers(init?.headers).get("x-csrf-token")).toBe("fixture");
    expect(new Uint8Array(await new Response(init?.body).arrayBuffer())).toEqual(bytes);
    return Response.json({ validation_status: "PENDING" }, { status: 201 });
  });
  vi.stubGlobal("fetch", fetcher);
  const request = new Request(`http://localhost:3000${casePath}`, {
    method: "POST", headers: { "content-type": "multipart/form-data; boundary=fixture", "x-csrf-token": "fixture" },
    body: bytes,
  });
  expect((await forwardAuthRequest(request)).status).toBe(201);
});

it("blocks uploads over the wire limit and preserves private download headers", async () => {
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response("123", { headers: {
    "Content-Type": "application/octet-stream", "Content-Disposition": 'attachment; filename="fixture.pdf"',
    "Content-Length": "3",
  } }));
  vi.stubGlobal("fetch", fetcher);
  const tooLarge = await forwardAuthRequest(new Request(`http://localhost:3000${casePath}`, {
    method: "POST", body: "fixture", headers: { "content-length": String(201 * 1024 * 1024) },
  }));
  expect(tooLarge.status).toBe(413);
  expect(fetcher).not.toHaveBeenCalled();
  const download = await forwardAuthRequest(new Request(`http://localhost:3000${downloadPath}`));
  expect(download.headers.get("content-disposition")).toBe('attachment; filename="fixture.pdf"');
  expect(download.headers.get("content-length")).toBe("3");
  expect(download.headers.get("cache-control")).toBe("private, no-store");
  expect(download.headers.get("x-content-type-options")).toBe("nosniff");
  expect(await download.text()).toBe("123");
});

it("offers downloads for accepted artifacts only", async () => {
  vi.stubGlobal("fetch", vi.fn<typeof fetch>().mockResolvedValue(Response.json({ next_cursor: null, items: [
    { id: artifactId, filename: "accepted.pdf", size_bytes: 10, validation_status: "ACCEPTED", data_classification: "SYNTHETIC" },
    { id: "pending", filename: "quarantined.pdf", size_bytes: 10, validation_status: "PENDING", data_classification: "SYNTHETIC" },
  ] })));
  render(<CaseArtifacts workspace={workspace} caseId={caseId} csrf="fixture" classification="SYNTHETIC" canUpload={false} canErase={false} />);
  const disclosure = screen.getByText("Artifacts").closest("details")!;
  disclosure.open = true;
  fireEvent(disclosure, new Event("toggle"));
  expect((await screen.findByRole("link", { name: "Download accepted.pdf" })).getAttribute("href")).toBe(downloadPath);
  expect(screen.getByText(/Quarantined pending validation/)).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Download quarantined.pdf" })).toBeNull();
});

it("confirms artifact erasure before hiding its download", async () => {
  const fetcher = vi.fn<typeof fetch>()
    .mockResolvedValueOnce(Response.json({ next_cursor: null, items: [
      { id: artifactId, filename: "accepted.pdf", size_bytes: 10, validation_status: "ACCEPTED", data_classification: "SYNTHETIC" },
    ] }))
    .mockResolvedValueOnce(new Response(null, { status: 202 }));
  vi.stubGlobal("fetch", fetcher);
  render(<CaseArtifacts workspace={workspace} caseId={caseId} csrf="fixture" classification="SYNTHETIC" canUpload={false} canErase />);
  const disclosure = screen.getByText("Artifacts").closest("details")!;
  disclosure.open = true;
  fireEvent(disclosure, new Event("toggle"));
  fireEvent.click(await screen.findByRole("button", { name: "Erase accepted.pdf" }));
  expect(screen.getByText(/Erased content may remain in backups/)).toBeTruthy();
  expect(fetcher).toHaveBeenCalledTimes(1);
  fireEvent.click(screen.getByRole("button", { name: "Confirm artifact erasure" }));
  expect(await screen.findByText("Artifact erasure requested.")).toBeTruthy();
  expect(screen.queryByRole("link", { name: "Download accepted.pdf" })).toBeNull();
  expect(fetcher.mock.calls[1]?.[0]).toBe(`/api/v1/workspaces/${workspace}/artifacts/${artifactId}`);
  expect(fetcher.mock.calls[1]?.[1]?.method).toBe("DELETE");
});
