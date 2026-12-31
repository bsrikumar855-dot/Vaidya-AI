import { expect, test } from "@playwright/test";
import { ROUTES } from "../../frontend/src/lib/routes";

const live = Boolean(process.env.E2E_BASE_URL);

for (const route of ROUTES) {
  test(`${route.path} renders its current state`, async ({ page }) => {
    const problems: string[] = [];
    page.on("pageerror", (e) => problems.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error" && !m.location().url.endsWith("/api/v1/auth/session")) {
        problems.push(m.text());
      }
    });

    const response = await page.goto(route.path.replace("[id]", "example"));
    expect(response?.status()).toBe(200);
    await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
    await expect(page.getByRole("note")).toContainText("Research and educational use only");
    if (route.path !== "/") {
      await expect(page.getByRole("heading", { level: 1 })).toHaveText(route.title);
      if (route.path === "/login") {
        await expect(page.getByRole("link", { name: "Continue to identity provider" })).toBeVisible();
      } else if (route.path === "/onboarding") {
        await expect(page.getByText(/Workspace setup unavailable|Sign in to access your workspaces/)).toBeVisible();
      } else if (route.path === "/cases") {
        await expect(page.getByText(/The case request could not be completed|Sign in to access cases/)).toBeVisible();
      } else if (route.path === "/cases/[id]") {
        await expect(page.getByRole("link", { name: "Choose a case from the workspace list" })).toBeVisible();
      } else if (route.path === "/documents" || route.path === "/imaging") {
        await expect(page.getByRole("link", { name: "Browse cases" })).toBeVisible();
      } else if (route.path === "/admin") {
        await expect(page.getByText(/Workspace administration unavailable|Sign in to administer a workspace/)).toBeVisible();
      } else {
        await expect(page.getByText("Not built yet.")).toBeVisible();
        if (!live) await expect(page.getByText("Backend unreachable")).toBeVisible();
      }
    }
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
    );
    expect(overflow).toBeLessThanOrEqual(0);
    expect(problems).toEqual([]);
  });
}

test("login offers no credential fields", async ({ page }) => {
  await page.goto("/login");
  await expect(page.locator("input:not([type=radio]), form")).toHaveCount(0);
});

test("theme choice survives a reload and is in the first HTML", async ({ page }) => {
  await page.goto("/dashboard");
  await page.getByText("Light", { exact: true }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  const html = await (await page.reload())!.text();
  expect(html).toMatch(/<html[^>]*data-theme="light"/);
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`skip link and navigation work from the keyboard in ${colorScheme} mode`, async ({ page, isMobile }) => {
    await page.emulateMedia({ colorScheme });
    await page.goto("/cases");
    await page.keyboard.press("Tab");
    const skipLink = page.getByRole("link", { name: "Skip to content" });
    await expect(skipLink).toBeFocused();
    await expect(skipLink).toHaveCSS("outline-style", "solid");
    await page.keyboard.press("Enter");
    await expect(page.locator("#main")).toBeFocused();

    const nav = page.getByRole("navigation", { name: "Primary" });
    const toggle = page.getByRole("button", { name: isMobile ? "Open menu" : "Hide menu" });
    await toggle.focus();
    await page.keyboard.press("Enter");
    if (isMobile) await expect(nav).toBeVisible();
    else await expect(nav).toBeHidden();
  });
}

test("unknown addresses return 404 and security headers are set", async ({ request }) => {
  const response = await request.get("/no-such-page");
  expect(response.status()).toBe(404);
  const headers = response.headers();
  expect(headers["content-security-policy"]).toContain("frame-ancestors 'none'");
  expect(headers["x-content-type-options"]).toBe("nosniff");
});
