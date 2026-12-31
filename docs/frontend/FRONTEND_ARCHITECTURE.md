# Frontend Architecture

Owner: Codex. Status: shell verified, evidence in [IMPLEMENTATION_STATUS.md](../development/IMPLEMENTATION_STATUS.md); every product feature `NOT_STARTED`.

## Stack in use

Next.js 16.5 (App Router, standalone output), React 19.3, TypeScript 6.0, Tailwind CSS 4.3, Geist from the `geist` package, Vitest, Playwright. Version reasons: [TECH_STACK.md](../architecture/TECH_STACK.md).

Libraries proposed in the brief are added by the task that first needs them, not before:

| Library | First needed for |
| --- | --- |
| Radix UI and shadcn/ui | First dialog, menu or combobox (case creation, M03) |
| TanStack Query | First client-side mutation or live job list (M02, M11) |
| Zustand | Viewer state shared across panels (M04, M05) |
| PDF.js | Document viewer (FR-0405) |
| Cornerstone3D | Imaging viewer (FR-0504) |
| React Flow | Workflow execution view (FR-1101) |
| Cytoscape.js | Evidence graph (FR-1001) |
| Recharts | Timeline measurements (FR-0901) |
| Motion, GSAP | Transitions CSS cannot express; pick one, justify the second ([ANIMATION_SYSTEM.md](ANIMATION_SYSTEM.md)) |

## Layout

| Path | Holds |
| --- | --- |
| `src/app/(public)`, `(auth)`, `(workspace)` | Routes grouped by shell. Pages stay thin. |
| `src/lib/routes.ts` | The typed route registry. Navigation, page titles, development pages and tests all read it. |
| `src/lib/platform.ts`, `platform-state.ts` | Request-time backend status. |
| `src/lib/evidence-path.ts` | The canonical 13-stage flow and the engines behind each stage. |
| `src/components/{ui,clinical,visualization,shell}` | Shared components ([registry](COMPONENT_REGISTRY.md)). |
| `src/features/<module>` | Create one folder per product module when it is built: components, data access and state that no other module imports. |
| `src/stores`, `src/hooks`, `components/motion` | Create when there is something to put in them. |
| `src/proxy.ts` | Per-request Content-Security-Policy with a nonce. |

## Data flow

1. A server component calls `getPlatform()`, which uses `@vaidya/api-client` with `BACKEND_INTERNAL_URL` (default `http://localhost:8000`) and a two-second timeout. The value is read at run time, so one image works in every environment.
2. `React.cache` shares that answer across one request. `connection()` keeps status out of the build output.
3. Failure becomes `{ reachable: false }`. Every status then reads "unknown", never "available".

Rules for feature work:

- Read through the API client and generated contract types; no hand-written copies of contract shapes.
- Reads happen on the server where possible. Mutations and job streams go through the browser with the session cookie, once authentication exists (SEC-01).
- Job progress uses `EventSource` with `Last-Event-ID` ([EVENT_CONTRACTS.md](../api/EVENT_CONTRACTS.md)). The stream is a hint; `GET /jobs/{job_id}` is the truth after a reconnect.
- Hiding a control is not authorization. The API denies ([AUTHORIZATION_MATRIX.md](../security/AUTHORIZATION_MATRIX.md)).
- `execution_mode: FIXTURE` content must carry a visible "Test fixture, not medical inference" label.
- Clinical content never goes into URLs, local storage, analytics or console logs.

## Security headers

`next.config.ts` sets the static headers. `src/proxy.ts` requires a request nonce for scripts, refuses framing and limits connections and browser workers to the same origin. `style-src` allows React inline styles.

Document Studio fetches accepted PDF bytes through the private artifact download gateway. PDF.js renders a single page to a bounded canvas in the browser with a same-origin parser worker. The keyboard-accessible reading view streams a bounded amount of embedded text for the current page and presents it as selectable plain text. It uses the same PDF bytes and cancels the read when the page changes or the reading view closes. The preview excludes interactive annotations, XFA and WebAssembly. Its only auxiliary resources are the character maps and fonts from the installed PDF.js package. Access to the PDF is checked again when retrieving its bytes. The protected download delivers the original PDF.

The bookmark panel resolves page destinations from the opened PDF. It limits the displayed outline, renders bookmark titles as plain text and follows only destinations that resolve to a page in the same document.

The page list navigates by physical page position in groups of 20. Optional printed labels are read from the opened PDF and serve as additional context for each page. The list remains usable with numeric positions when the PDF has no labels.

Imaging Studio verifies that PNG or JPEG metadata matches the selected case and that the artifact was accepted before retrieving its bytes. The protected content route checks access again. The browser renders the original bytes from a local object URL, which is released when the viewer closes. Zoom changes the display size in a scrollable viewport.

The viewer enforces the 50 MiB limit while reading the response body, including when the length header is missing or inaccurate. Failed and timed-out requests can be retried through the protected route. Password-protected files can be downloaded and opened with their password.

## Building a planned page

1. Read its entry in [PAGE_SPECIFICATIONS.md](PAGE_SPECIFICATIONS.md) and its backlog task.
2. Replace `<DevelopmentPage>` in that `page.tsx`. Keep the unavailable state: the page must still render when its engines are not.
3. Update the e2e expectation for that route and add feature tests.

## Commands

Run from the repository root with `-w @vaidya/frontend`: `npm run dev`, `build`, `lint`, `typecheck`, `test`, `e2e`. The container builds with `docker build -f frontend/Dockerfile .` and reports its own health at `/healthz`.
