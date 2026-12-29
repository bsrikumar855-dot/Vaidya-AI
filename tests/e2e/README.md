# End-to-end tests

Playwright smoke tests for all 18 routes, on a desktop and a phone profile. Configuration: `frontend/playwright.config.ts`. Owner: Codex.

Against the built frontend with no backend (checks the unreachable state):

```bash
npm run build -w @vaidya/frontend
```

```bash
npm run e2e -w @vaidya/frontend
```

Against a running stack:

```bash
E2E_BASE_URL=http://localhost:3000 npm run e2e -w @vaidya/frontend
```

`@playwright/test` is pinned because each version needs its matching browser. On a new machine run `npx playwright install chromium` once. Never put real or realistic patient data in these tests.
