import { expect, test } from "@playwright/test";

const workspace = "5013ccb7-5894-408f-9523-c42161600bd5";
const caseId = "86fc6fa4-3deb-414e-8c43-29e8aa7eb398";
const artifact = "61559dbf-76af-4894-b491-694d039c5cd5";
const caseApi = `/api/v1/workspaces/${workspace}/cases/${caseId}`;
const artifactApi = `/api/v1/workspaces/${workspace}/artifacts/${artifact}`;
const selection = `/imaging?workspace=${workspace}&case=${caseId}&artifact=${artifact}`;
const png = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAABAAAAAICAAAAADVHSBLAAAAEklEQVR4nGNsYEAFTGh8OgkAAEhIAJDMoq64AAAAAElFTkSuQmCC", "base64");
const jpeg = Buffer.from("/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAgGBgcGBQgHBwcJCQgKDBQNDAsLDBkSEw8UHRofHh0aHBwgJC4nICIsIxwcKDcpLDAxNDQ0Hyc5PTgyPC4zNDL/wAALCAAIABABAREA/8QAHwAAAQUBAQEBAQEAAAAAAAAAAAECAwQFBgcICQoL/8QAtRAAAgEDAwIEAwUFBAQAAAF9AQIDAAQRBRIhMUEGE1FhByJxFDKBkaEII0KxwRVS0fAkM2JyggkKFhcYGRolJicoKSo0NTY3ODk6Q0RFRkdISUpTVFVWV1hZWmNkZWZnaGlqc3R1dnd4eXqDhIWGh4iJipKTlJWWl5iZmqKjpKWmp6ipqrKztLW2t7i5usLDxMXGx8jJytLT1NXW19jZ2uHi4+Tl5ufo6erx8vP09fb3+Pn6/9oACAEBAAA/ACiv/9k=", "base64");
const metadata = {
  id: artifact, workspace_id: workspace, case_id: caseId, filename: "synthetic.png",
  kind: "MEDICAL_IMAGE", media_type: "image/png", validation_status: "ACCEPTED",
  data_classification: "SYNTHETIC", size_bytes: png.length,
};

test("opens an accepted case image and zooms without another content request", async ({ page }) => {
  let requests = 0;
  await page.route("**/api/v1/auth/session", (route) => route.fulfill({ json: {
    user_id: "synthetic-viewer", display_name: "Synthetic viewer", expires_at: "2030-01-01T00:00:00Z",
    csrf_token: "fixture", memberships: [{ workspace_id: workspace, roles: ["viewer"] }],
  } }));
  await page.route(`**${caseApi}`, (route) => route.fulfill({ headers: { ETag: '"1"' }, json: {
    id: caseId, workspace_id: workspace, title: "Synthetic case", subject_pseudonym: "fixture",
    data_classification: "SYNTHETIC", updated_at: "2030-01-01T00:00:00Z", version: 1, status: "OPEN",
  } }));
  await page.route(`**${caseApi}/artifacts`, (route) => route.fulfill({ json: {
    items: [metadata, { ...metadata, id: "pending", filename: "pending.png", validation_status: "PENDING" }],
    next_cursor: null,
  } }));
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => {
    requests += 1;
    return route.fulfill({ contentType: "application/octet-stream", body: png });
  });

  await page.goto(`/cases/${caseId}?workspace=${workspace}`);
  await page.getByText("Artifacts", { exact: true }).click();
  await expect(page.getByRole("link", { name: "View image for pending.png" })).toHaveCount(0);
  await page.getByRole("link", { name: "View image for synthetic.png" }).click();
  const image = page.getByRole("img", { name: "Source image: synthetic.png" });
  await expect(image).toBeVisible();
  expect(await image.evaluate((element: HTMLImageElement) => element.naturalWidth)).toBe(16);
  const viewport = page.getByRole("region", { name: "Image preview" });
  await page.getByRole("button", { name: "Zoom in" }).press("Enter");
  await expect(page.getByLabel("Image scale")).toHaveText("125%");
  expect(await viewport.evaluate((element) => element.scrollWidth > element.clientWidth)).toBeTruthy();
  await page.getByRole("button", { name: "Reset zoom" }).click();
  await expect(page.getByLabel("Image scale")).toHaveText("100%");
  await expect(page.getByText("Image analysis unavailable")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download original" })).toHaveAttribute("href", `${artifactApi}/content`);
  expect(requests).toBe(1);
});

test("decodes JPEG while keeping the original as a protected download", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: {
    ...metadata, filename: "synthetic.jpg", media_type: "image/jpeg", size_bytes: jpeg.length,
  } }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: jpeg }));
  await page.goto(selection);
  await expect(page.getByRole("img", { name: "Source image: synthetic.jpg" })).toBeVisible();
});

test("does not retrieve image bytes for a different case", async ({ page }) => {
  let requests = 0;
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: { ...metadata, case_id: workspace } }));
  await page.route(`**${artifactApi}/content`, (route) => {
    requests += 1;
    return route.fulfill({ body: png });
  });
  await page.goto(selection);
  await expect(page.getByText("Image source unavailable")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download original" })).toHaveCount(0);
  expect(requests).toBe(0);
});

test("withholds the preview when content access is revoked", async ({ page }) => {
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: metadata }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ status: 404 }));
  await page.goto(selection);
  await expect(page.getByText("Image source unavailable")).toBeVisible();
  await expect(page.getByRole("img", { name: /Source image/ })).toHaveCount(0);
});

test("offers the original when the authorized bytes cannot be decoded", async ({ page }) => {
  const invalid = "undecodable fixture";
  await page.route(`**${artifactApi}`, (route) => route.fulfill({ json: { ...metadata, size_bytes: invalid.length } }));
  await page.route(`**${artifactApi}/content`, (route) => route.fulfill({ body: invalid }));
  await page.goto(selection);
  await expect(page.getByText("Image could not be decoded")).toBeVisible();
  await expect(page.getByRole("link", { name: "Download original" })).toBeVisible();
});
