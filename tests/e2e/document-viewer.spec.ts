import { expect, test } from "@playwright/test";
import { dirname, join } from "node:path";

const workspace = "5013ccb7-5894-408f-9523-c42161600bd5";
const caseId = "86fc6fa4-3deb-414e-8c43-29e8aa7eb398";
const artifact = "61559dbf-76af-4894-b491-694d039c5cd5";
const selection = `/documents?workspace=${workspace}&case=${caseId}&artifact=${artifact}`;
const caseDocuments = `/documents?workspace=${workspace}&case=${caseId}`;
const caseApi = `/api/v1/workspaces/${workspace}/cases/${caseId}`;
const artifactApi = `/api/v1/workspaces/${workspace}/artifacts/${artifact}`;
const metadata = {
  id: artifact, workspace_id: workspace, case_id: caseId, filename: "synthetic.pdf",
  kind: "CLINICAL_DOCUMENT", media_type: "application/pdf", validation_status: "ACCEPTED",
};
const caseData = {
  id: caseId, workspace_id: workspace, title: "Synthetic document case", subject_pseudonym: "synthetic-subject",
  status: "OPEN", data_classification: "SYNTHETIC", version: 1, updated_at: "2030-01-01T00:00:00Z",
};

function session(roles: string[]) {
  return {
    user_id: "synthetic-reader", display_name: "Synthetic reader", expires_at: "2030-01-01T00:00:00Z",
    csrf_token: "test-csrf", memberships: [{ workspace_id: workspace, roles }],
  };
}

function fixturePdf(withBookmarks = false) {
  const mark = "0 0 0 rg 10 10 30 30 re f\n";
  const text = "BT /F1 8 Tf 10 65 Td (<strong>Synthetic text</strong>) Tj 0 -12 Td (Second source line) Tj ET\n";
  const objects = [
    withBookmarks
      ? "<< /Type /Catalog /Pages 2 0 R /Outlines 8 0 R /Dests << /summary [4 0 R /Fit] >> >>"
      : "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 100] /Resources << /Font << /F1 7 0 R >> >> /Contents [5 0 R 6 0 R] >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 160 120] /Resources << >> /Contents 5 0 R >>",
    `<< /Length ${mark.length} >>\nstream\n${mark}endstream`,
    `<< /Length ${text.length} >>\nstream\n${text}endstream`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  if (withBookmarks) {
    objects.push(
      "<< /Type /Outlines /First 9 0 R /Last 13 0 R /Count 5 >>",
      "<< /Title (Start here) /Parent 8 0 R /Next 11 0 R /Dest [3 0 R /Fit] /First 10 0 R /Last 10 0 R /Count 1 >>",
      "<< /Title (Summary) /Parent 9 0 R /Dest (summary) >>",
      "<< /Title (External site) /Parent 8 0 R /Prev 9 0 R /Next 12 0 R /A << /S /URI /URI (https://example.invalid/) >> >>",
      "<< /Title (Missing section) /Parent 8 0 R /Prev 11 0 R /Next 13 0 R /Dest (missing) >>",
      "<< /Title (End) /Parent 8 0 R /Prev 12 0 R /Dest [4 0 R /Fit] >>",
    );
  }
  return pdfFromObjects(objects);
}

function labeledPdf(pageCount: number) {
  const pages = Array.from({ length: pageCount }, (_, index) => `${index + 4} 0 R`);
  return pdfFromObjects([
    "<< /Type /Catalog /Pages 2 0 R /PageLabels << /Nums [0 << /S /r >> 2 << /P (Appendix-) /S /D >>] >> >>",
    `<< /Type /Pages /Count ${pageCount} /Kids [${pages.join(" ")}] >>`,
    "<< /Length 0 >>\nstream\nendstream",
    ...pages.map(() => "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 100] /Resources << >> /Contents 3 0 R >>"),
  ]);
}

function pdfFromObjects(objects: string[]) {
  let body = "%PDF-1.4\n";
  const offsets = objects.map((object, index) => {
    const offset = body.length;
    body += `${index + 1} 0 obj\n${object}\nendobj\n`;
    return String(offset).padStart(10, "0");
  });
  const size = objects.length + 1;
  return Buffer.from(body + `xref\n0 ${size}\n0000000000 65535 f \n${offsets.map((offset) => `${offset} 00000 n \n`).join("")}`
    + `trailer\n<< /Size ${size} /Root 1 0 R >>\nstartxref\n${body.length}\n%%EOF\n`);
}

test("renders a protected PDF and supports navigation, zoom and page links", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({
    contentType: "application/octet-stream",
    headers: { "Content-Disposition": 'attachment; filename="synthetic.pdf"', "Cache-Control": "private, no-store" },
    body: fixturePdf(),
  }));
  const workers: string[] = [];
  page.on("worker", (worker) => workers.push(worker.url()));
  const response = await page.goto(selection);
  expect(response?.headers()["content-security-policy"]).toContain("worker-src 'self'");
  const firstPage = page.getByRole("img", { name: "PDF page 1" });
  await expect(firstPage).toBeVisible();
  expect(workers.some((url) => url.startsWith(new URL(page.url()).origin))).toBeTruthy();
  expect(await firstPage.evaluate((canvas: HTMLCanvasElement) =>
    Array.from(canvas.getContext("2d")!.getImageData(20, 70, 1, 1).data),
  )).toEqual([0, 0, 0, 255]);
  await expect(page.getByRole("button", { name: "Previous page" })).toBeDisabled();
  await page.getByRole("button", { name: "Zoom in" }).click();
  await expect(firstPage).toHaveAttribute("width", "250");
  await page.getByRole("button", { name: "Next page" }).click();
  const secondPage = page.getByRole("img", { name: "PDF page 2" });
  await expect(secondPage).toBeVisible();
  await expect(page.getByRole("button", { name: "Next page" })).toBeDisabled();
  const href = await page.getByRole("link", { name: "Link to page 2" }).getAttribute("href");
  expect(href).toContain("page=2");
  await page.goto(new URL(href!, page.url()).href);
  await expect(secondPage).toBeVisible();
  await page.getByRole("spinbutton", { name: "Page" }).fill("1");
  await page.getByRole("button", { name: "Go", exact: true }).click();
  await expect(firstPage).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(
    await page.evaluate(() => window.innerWidth),
  );
});

test("withholds the preview when artifact content access is revoked", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ status: 404 }));
  await page.goto(selection);
  await expect(page.getByText("PDF preview unavailable")).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
  await expect(page.getByText("Read source text")).toHaveCount(0);
  await expect(page.getByText("Document bookmarks")).toHaveCount(0);
});

test("opens a case PDF list and previews an upload only after acceptance", async ({ page }) => {
  const attachApi = `${caseApi}/artifacts`;
  const uploads: { key: string | null; body: string | null; csrf: string | null }[] = [];
  const row = { ...metadata, filename: "synthetic-upload.pdf", data_classification: "SYNTHETIC", size_bytes: fixturePdf().length };
  await page.route("**/api/v1/auth/session", (route) => route.fulfill({ json: session(["researcher"]) }));
  await page.route(`**${caseApi}`, (route) => route.fulfill({ headers: { ETag: '"1"' }, json: caseData }));
  await page.route(`**${attachApi}*`, async (route) => {
    const request = route.request();
    if (request.method() === "POST") {
      uploads.push({
        key: await request.headerValue("idempotency-key"), body: request.postData(),
        csrf: await request.headerValue("x-csrf-token"),
      });
      await route.fulfill({ status: 201, json: { ...row, validation_status: uploads.length === 1 ? "PENDING" : "ACCEPTED" } });
      return;
    }
    const next = new URL(request.url()).searchParams.get("cursor");
    await route.fulfill({ json: next ? { items: [], next_cursor: null } : {
      items: [{ ...row, id: "synthetic-image", kind: "MEDICAL_IMAGE", media_type: "image/png", filename: "synthetic.png" }],
      next_cursor: "next-page",
    } });
  });
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: row }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: fixturePdf() }));

  await page.goto(`/cases/${caseId}?workspace=${workspace}`);
  await page.getByRole("link", { name: "Open Document Studio" }).click();
  await expect(page.getByRole("heading", { name: caseData.title })).toBeVisible();
  await expect(page.getByText("No PDFs in the loaded results")).toBeVisible();
  await expect(page.getByText("synthetic.png")).toHaveCount(0);
  await page.getByRole("button", { name: "Load more results" }).click();
  await expect(page.getByText("No PDFs in this case")).toBeVisible();

  const chooser = page.getByLabel("PDF file");
  await expect(chooser).toHaveAttribute("accept", "application/pdf,.pdf");
  await chooser.setInputFiles({ name: row.filename, mimeType: "application/pdf", buffer: fixturePdf() });
  const submit = page.getByRole("button", { name: "Upload PDF" });
  await submit.click();
  await expect(page.getByRole("list", { name: "Case PDFs" }).getByText("Quarantined pending validation")).toBeVisible();
  const preview = page.getByRole("link", { name: `View source for ${row.filename}` });
  await expect(preview).toHaveCount(0);
  await submit.click();
  await expect(preview).toBeVisible();
  expect(uploads).toHaveLength(2);
  expect(uploads[0]?.key).toBeTruthy();
  expect(uploads[1]?.key).toBe(uploads[0]?.key);
  expect(uploads[1]?.csrf).toBe("test-csrf");
  expect(uploads[1]?.body).toMatch(/name="kind"\r?\n\r?\nCLINICAL_DOCUMENT/);
  expect(uploads[1]?.body).toMatch(/name="modality"\r?\n\r?\nDOCUMENT/);
  expect(uploads[1]?.body).toMatch(/name="data_classification"\r?\n\r?\nSYNTHETIC/);
  await preview.click();
  await expect(page.getByRole("img", { name: "PDF page 1" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Case documents" })).toHaveAttribute("href", caseDocuments);
});

for (const { roles, status } of [{ roles: ["viewer"], status: "OPEN" }, { roles: ["owner"], status: "ARCHIVED" }]) {
  test(`lists PDFs in an ${status.toLowerCase()} case with the ${roles[0]} role and keeps upload unavailable`, async ({ page }) => {
    await page.route("**/api/v1/auth/session", (route) => route.fulfill({ json: session(roles) }));
    await page.route(`**${caseApi}`, (route) => route.fulfill({ headers: { ETag: '"1"' }, json: { ...caseData, status } }));
    await page.route(`**${caseApi}/artifacts`, (route) => route.fulfill({ json: { items: [], next_cursor: null } }));
    await page.goto(caseDocuments);
    await expect(page.getByText("No PDFs in this case")).toBeVisible();
    await expect(page.getByRole("button", { name: "Upload PDF" })).toHaveCount(0);
  });
}

test("does not list or offer uploads when the case cannot be accessed", async ({ page }) => {
  let listRequests = 0;
  await page.route("**/api/v1/auth/session", (route) => route.fulfill({ json: session(["researcher"]) }));
  await page.route(`**${caseApi}`, (route) => route.fulfill({ status: 404 }));
  await page.route(`**${caseApi}/artifacts`, (route) => {
    listRequests += 1;
    return route.fulfill({ status: 404 });
  });
  await page.goto(caseDocuments);
  await expect(page.getByText("The requested resource is unavailable")).toBeVisible();
  await expect(page.getByRole("button", { name: "Upload PDF" })).toHaveCount(0);
  expect(listRequests).toBe(0);
});

test("keeps upload unavailable if artifact access is denied after the case loads", async ({ page }) => {
  await page.route("**/api/v1/auth/session", (route) => route.fulfill({ json: session(["researcher"]) }));
  await page.route(`**${caseApi}`, (route) => route.fulfill({ headers: { ETag: '"1"' }, json: caseData }));
  await page.route(`**${caseApi}/artifacts`, (route) => route.fulfill({ status: 404 }));
  await page.goto(caseDocuments);
  await expect(page.getByText("Artifact request failed")).toBeVisible();
  await expect(page.getByRole("button", { name: "Upload PDF" })).toHaveCount(0);
});

test("opens internal PDF bookmarks and leaves external and broken destinations inactive", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: fixturePdf(true) }));
  await page.goto(selection);
  const disclosure = page.getByText("Document bookmarks", { exact: true });
  await disclosure.press("Enter");
  const outline = page.getByRole("navigation", { name: "PDF bookmarks" });
  const start = outline.getByRole("button", { name: "Start here · Page 1" });
  const summary = outline.getByRole("button", { name: "Summary · Page 2" });
  await expect(start).toHaveAttribute("aria-current", "page");
  await expect(outline.getByText("Missing section · Page unavailable")).toBeVisible();
  await expect(outline.getByText("External site")).toHaveCount(0);
  await expect(outline.getByRole("link")).toHaveCount(0);
  await summary.press("Enter");
  await expect(page.getByRole("img", { name: "PDF page 2" })).toBeVisible();
  await expect(page.getByRole("region", { name: "PDF page preview" })).toBeFocused();
  await expect(summary).toHaveAttribute("aria-current", "page");
  await start.click();
  await expect(page.getByRole("img", { name: "PDF page 1" })).toBeVisible();
});

test("retains page navigation for a PDF without bookmarks", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: fixturePdf() }));
  await page.goto(selection);
  await page.getByText("Document bookmarks", { exact: true }).click();
  await expect(page.getByText("No internal bookmarks in this document")).toBeVisible();
  await page.getByText("Page list", { exact: true }).click();
  await page.getByRole("navigation", { name: "PDF page list" }).getByRole("button", { name: "Page 2", exact: true }).click();
  await expect(page.getByRole("img", { name: "PDF page 2" })).toBeVisible();
});

test("shows labeled PDF pages in bounded ranges and keeps links tied to physical pages", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: labeledPdf(23) }));
  await page.goto(selection);
  await page.getByText("Page list", { exact: true }).press("Enter");
  const list = page.getByRole("navigation", { name: "PDF page list" });
  await expect(list.getByRole("button", { name: "Page 1, i", exact: true })).toHaveAttribute("aria-current", "page");
  await expect(list.getByRole("listitem")).toHaveCount(20);
  await expect(list.getByRole("button", { name: "Previous page range" })).toBeDisabled();
  await list.getByRole("button", { name: "Next page range" }).click();
  await expect(list.getByText("Pages 21–23 of 23")).toBeVisible();
  await expect(list.getByRole("listitem")).toHaveCount(3);
  await expect(list.getByRole("button", { name: "Next page range" })).toBeDisabled();
  await expect(page.getByRole("img", { name: "PDF page 1" })).toBeVisible();
  const appendix = list.getByRole("button", { name: "Page 21, Appendix-19", exact: true });
  await appendix.press("Enter");
  await expect(page.getByRole("img", { name: "PDF page 21" })).toBeVisible();
  await expect(page.getByRole("region", { name: "PDF page preview" })).toBeFocused();
  await expect(appendix).toHaveAttribute("aria-current", "page");
  await expect(page.getByRole("link", { name: "Link to page 21" })).toHaveAttribute("href", /[?&]page=21$/);
  await page.getByRole("button", { name: "Previous page", exact: true }).click();
  await expect(list.getByText("Pages 1–20 of 23")).toBeVisible();
  await expect(list.getByRole("button", { name: "Page 20, Appendix-18", exact: true })).toHaveAttribute("aria-current", "page");
});

test("reads the current page's embedded text as plain text and identifies a page without text", async ({ page }) => {
  let contentRequests = 0;
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => {
    contentRequests += 1;
    return route.fulfill({ body: fixturePdf() });
  });
  await page.goto(selection);
  const disclosure = page.getByText("Read source text", { exact: true });
  await expect(disclosure).toBeVisible();
  await expect(page.getByRole("region", { name: "Source text for page 1" })).toHaveCount(0);
  await disclosure.focus();
  await disclosure.press("Enter");
  const first = page.getByRole("region", { name: "Source text for page 1" });
  await expect(first.getByText(/<strong>Synthetic text<\/strong>\s+Second source line/)).toBeVisible();
  await expect(first.locator("strong")).toHaveCount(0);

  await page.getByRole("button", { name: "Next page" }).click();
  await expect(first).toHaveCount(0);
  const second = page.getByRole("region", { name: "Source text for page 2" });
  await expect(second.getByText("No embedded text found on this page")).toBeVisible();
  await expect(page.getByRole("img", { name: "PDF page 2" })).toBeVisible();
  await disclosure.press("Enter");
  await expect(second).toHaveCount(0);
  expect(contentRequests).toBe(1);
});

test("reports an unreadable PDF without displaying a page", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: "invalid synthetic data" }));
  await page.goto(selection);
  await expect(page.getByText("This PDF could not be read")).toBeVisible();
  await expect(page.getByText("Check the original PDF for damage or upload a readable copy.")).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
});

test("explains why a password-protected PDF cannot be previewed", async ({ page }, testInfo) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({
    path: join(dirname(testInfo.file), "fixtures", "synthetic-password-protected.pdf"),
  }));
  await page.goto(selection);
  await expect(page.getByText("This PDF is password-protected")).toBeVisible();
  await expect(page.getByText("Download the original PDF and open it with its password.")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download PDF" })).toBeVisible();
  await expect(page.locator("canvas")).toHaveCount(0);
});

test("retries a failed PDF preview using the authenticated content route again", async ({ page }) => {
  let requests = 0;
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => {
    requests += 1;
    return route.fulfill(requests === 1 ? { status: 503 } : { body: fixturePdf() });
  });
  await page.goto(selection);
  await expect(page.getByText("PDF preview could not be loaded")).toBeVisible();
  await page.getByRole("button", { name: "Retry PDF preview" }).click();
  await expect(page.getByRole("img", { name: "PDF page 1" })).toBeVisible();
  expect(requests).toBe(2);
});

test("offers a retry when a PDF preview cannot finish before its timeout", async ({ page }) => {
  const pending = Promise.withResolvers<void>();
  await page.clock.install();
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, async (route) => {
    await pending.promise;
    await route.abort().catch(() => undefined);
  });
  try {
    const contentRequest = page.waitForRequest(`**${artifactApi}/content`);
    await page.goto(selection);
    await contentRequest;
    await page.clock.fastForward(120_001);
    await expect(page.getByText("PDF preview timed out")).toBeVisible();
    await expect(page.getByRole("button", { name: "Retry PDF preview" })).toBeVisible();
    await expect(page.locator("canvas")).toHaveCount(0);
  } finally {
    pending.resolve();
  }
});

test("serves only the packaged PDF fonts and character maps", async ({ request }) => {
  const font = await request.get("/pdf-resources/standard_fonts/FoxitFixed.pfb");
  expect(font.ok()).toBeTruthy();
  expect(font.headers()["content-type"]).toBe("application/octet-stream");
  expect((await font.body()).length).toBeGreaterThan(0);
  expect((await request.get("/pdf-resources/cmaps/Adobe-Japan1-UCS2.bcmap")).ok()).toBeTruthy();
  expect((await request.get("/pdf-resources/standard_fonts/package.json")).status()).toBe(404);
  expect((await request.get("/pdf-resources/build/pdf.worker.mjs")).status()).toBe(404);
});
