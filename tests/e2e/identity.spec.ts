import { expect, test } from "@playwright/test";

const username = process.env.E2E_KEYCLOAK_USERNAME;
const password = process.env.E2E_KEYCLOAK_PASSWORD;
const keycloak = process.env.E2E_KEYCLOAK_ORIGIN;

test("a Keycloak user signs in through the browser and revokes the session", async ({ page }) => {
  test.skip(!process.env.E2E_BASE_URL || !keycloak || !username || !password,
    "Needs a running identity profile and a synthetic Keycloak test account");
  const providerOrigin = new URL(keycloak!).origin;
  await page.goto("/login");
  await page.getByRole("link", { name: "Continue to identity provider" }).click();
  await page.waitForURL((url) => url.origin === providerOrigin);
  await page.locator("#username").fill(username!);
  await page.locator("#password").fill(password!);
  await page.locator("#kc-login").click();

  await expect(page).toHaveURL(/\/onboarding$/);
  await expect(page.getByRole("heading", { name: "Your workspaces" })).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByRole("link", { name: "Go to sign in" })).toBeVisible();
  const response = await page.request.get("/api/v1/auth/session");
  expect(response.status()).toBe(401);
});
