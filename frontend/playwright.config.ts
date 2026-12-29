import { defineConfig, devices } from "@playwright/test";

// Without E2E_BASE_URL the tests start the built app against a closed backend port.
const external = process.env.E2E_BASE_URL;
const port = 3100;

export default defineConfig({
  testDir: "../tests/e2e",
  outputDir: "test-results",
  reporter: "list",
  use: { baseURL: external ?? `http://localhost:${port}` },
  projects: [
    { name: "desktop", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile", use: { ...devices["Pixel 7"] } },
  ],
  webServer: external
    ? undefined
    : {
        command: `npx next start --port ${port}`,
        url: `http://localhost:${port}/healthz`,
        env: { BACKEND_INTERNAL_URL: "http://127.0.0.1:9" },
      },
});
