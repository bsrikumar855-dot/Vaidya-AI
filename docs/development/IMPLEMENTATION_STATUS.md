# Implementation Status

Current phase: **Phase 1 platform core in progress, with independent Phase 2 platform work underway.** The owner approved the foundation on 2026-12-29. Current platform evidence is in the [Codex status](CODEX_IMPLEMENTATION_STATUS.md) and [platform audit](../audits/PLATFORM_AUDIT_REPORT.md). The [master backlog](MASTER_BACKLOG.md) tracks acceptance per task, and [traceability](REQUIREMENTS_TRACEABILITY.md) tracks function, test and release evidence separately.

## Summary

| Area | Status | Reality |
| --- | --- | --- |
| Shared contracts | WORKING | Schemas, generated types and safety conditions, tested in both languages |
| Backend foundation | WORKING | Health, readiness and capabilities |
| Frontend foundation | WORKING | Shell, shared states and route navigation |
| Engines E01–E24, agents A01–A08 | SCAFFOLDED | Registered and specified; every call answers `NOT_IMPLEMENTED` |
| Models | NOT_STARTED | No checkpoint; all `UNAVAILABLE` |
| Authentication, workspaces and cases | PARTIAL | Implemented core APIs and screens, verified in-app invitations, role administration and restricted cases. Live Keycloak, retention and future-resource permission checks remain |
| Artifact transport | PARTIAL | Private storage, quarantine and restricted-case downloads verified against native SeaweedFS, test-signature ClamAV and PostgreSQL. An operator can reconcile redundant copies for accepted uploads |
| Platform erasure | PARTIAL | Case and artifact requests are queued with owner-managed holds. An operator can process erasure and opt into quarantine expiry. Production scheduling, backups and future analysis stores remain |
| Document studio | PARTIAL | Authorized users can list and upload PDFs for a case. Accepted PDFs support inline preview, page navigation, internal bookmarks, zoom, selectable embedded source text and authenticated downloads. Clinical extraction, OCR warnings and source highlighting remain pending |
| Durable jobs | NOT_STARTED | Documented interfaces and proposed execution schema |
| Knowledge sources and retrieval | NOT_STARTED | Documented only |
| Medical functionality | NOT_STARTED | None exists |
| Imaging studio | PARTIAL | Accepted case PNG and JPEG artifacts open in a protected viewer with zoom and original download. DICOM and analysis remain pending |

## Evidence

Record command, exit status, result and environment. Use passed, failed, skipped, blocked or not run.

Case search now matches a literal title or pseudonym substring and applies status before paginating the authorized workspace. The focused PostgreSQL and OpenAPI run passed 78 tests and the frontend case tests passed five. The generated API passed the pinned compatibility check. The full Windows repository run passed 554 Python tests, 150 Python contract tests and 170 JavaScript tests. It skipped three live-provider tests and Compose and hit the existing `os.fork()` recovery-test failure. A TypeScript assertion issue in the first run was corrected and workspace type checks passed on rerun. Playwright passed 88 tests with two live Keycloak skips.

After merging the PR #15 baseline, the Windows Python rerun reported 708 passed, six skipped and three failures. Case tests passed. The remaining failures were the `os.fork()` recovery test, a synthetic dataset banner encoding mismatch and a fixture checksum mismatch. The dataset tests pass the banner assertion with `PYTHONUTF8=1`. The checksum still differs on Windows. Linux CI provides the combined integration check.

The combined platform checkpoint adds archived-case restoration through the protected gateway and the versioned API. PostgreSQL tests verify the authorization, audit, version and erasure boundaries. The pinned OpenAPI compatibility check passed against the published Phase 2 API snapshot. The [completion checkpoint](../audits/PLATFORM_COMPLETION_CHECKPOINT.md), [endpoint coverage](../audits/API_ENDPOINT_COVERAGE.md) and [durable execution review](../audits/DURABLE_EXECUTION_REVIEW.md) record the current evidence and gates.

The combined Windows check ran with local PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Its Python suite reported 553 passed, 3 live-provider skips and one failure in the intelligence process-kill test because Windows lacks `os.fork()`. The separate Python contract run passed 150 tests, JavaScript passed 169 and Playwright passed 88 with two live Keycloak skips. Lint, type checks, production build and repository validation passed. Docker Compose was skipped because Docker was unavailable.

For the protected Imaging Studio viewer, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 169 JavaScript tests, 149 Python contract checks and the production build. The Python tests used PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Playwright passed 88 desktop and mobile tests. Docker Compose, three live-provider tests and two live Keycloak tests were skipped.

For the PDF page list, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 169 JavaScript workspace tests and 149 Python contract checks. The Python suite used PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Three live-provider tests and Docker Compose were skipped. Playwright passed 78 desktop and mobile tests, including keyboard page selection, printed labels, range paging and physical page links. Two live Keycloak browser tests were skipped.

For PDF preview failure handling, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 169 JavaScript workspace tests and 149 Python contract checks. The Python suite used PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Three live-provider tests and Docker Compose were skipped. Playwright passed 76 desktop and mobile tests, including password-protected PDFs, damaged files, retries and a forced timeout. Two live Keycloak browser tests were skipped.

For case-scoped PDF listing and upload, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 166 JavaScript workspace tests and 149 Python contract checks. The Python suite used PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Three live-provider tests and Docker Compose were skipped. `npm run e2e -w @vaidya/frontend` passed 70 desktop and mobile tests, including quarantine, retry, archived cases and denied artifact access. Two live Keycloak browser tests were skipped.

For PDF bookmark navigation, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 166 JavaScript workspace tests and 149 Python contract checks. The Python suite used PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Three live-provider tests and Docker Compose verification were skipped. `npm run e2e -w @vaidya/frontend` passed 60 desktop and mobile tests. Two live Keycloak browser tests were skipped.

For the embedded PDF text view, `scripts/dev.py check --skip-compose` passed with 499 Python tests, 166 JavaScript workspace tests and the separate contract checks. PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures were enabled. Three live-provider tests and Compose were skipped. `npm run e2e -w @vaidya/frontend` passed 56 desktop and mobile tests, including keyboard access, page changes, plain-text markup handling and reuse of the protected download. Two live Keycloak browser tests were skipped.

For the PRD mapping and inline viewer, the [PRD backlog map](PRD_BACKLOG_MAP.md) was checked against the repository requirement and task IDs. `scripts/dev.py check --skip-compose` passed with 499 Python tests, 3 live-provider skips, 166 JavaScript workspace tests and the separate contract checks. The Python run used disposable PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. `npm run e2e -w @vaidya/frontend -- document-viewer.spec.ts shell.spec.ts` passed 54 desktop and mobile tests. The standalone server served its packaged PDF font assets and refused an unsupported resource path. `npm audit --omit=dev` reported zero vulnerabilities. Compose was skipped because Docker was unavailable.

On `feature/codex-phase2`, `scripts/dev.py check --skip-compose` passed lint, type checks, Python and JavaScript tests, contract checks, the production build and repository validation. The full Python suite passed 499 tests with disposable PostgreSQL, SeaweedFS, ClamAV and Redis-compatible fixtures. Three live-provider tests were skipped. The JavaScript workspace suites passed 166 tests, including 10 source navigation, access and artifact gateway tests. The Document studio landing page passed Playwright smoke tests on desktop and mobile. Docker Compose verification was skipped because Docker was unavailable.

The generated API client passed TypeScript 6 type checking and request tests. Its isolated generation dependencies reported zero vulnerabilities in npm audit. The pinned compatibility command accepted identical schemas and failed on a fixture with the case route removed. The first hosted compatibility comparison requires a base revision with a generated snapshot.

The request-limit checkpoint exercised 287 Python tests with disposable PostgreSQL, SeaweedFS, ClamAV and a Redis-compatible TCP fixture. After separating the SDK prototype, the branch rerun passed 238 Python tests and 158 JavaScript tests. The rerun skipped 49 fixture-dependent Python tests. Bandit passed, and npm reported zero vulnerabilities on the published lockfile. The SDK prototype's compatibility check detected removed case operations. Its dependency audit blocked publication of the prototype. Live Keycloak and production Redis and ClamAV verification remain blocked.

The retention and restore checkpoint passed 282 Python tests and 158 JavaScript tests, lint, types, contracts, the production build and Bandit. A local `pg_dump`/`pg_restore` drill replayed a completed erasure into an older PostgreSQL snapshot and removed the restored synthetic object. An independent SeaweedFS drill deleted three historical versions and a delete marker while preserving a neighboring key. The Windows host lacked Docker and systemd, so timer startup and Compose remain unverified.

The platform erasure checkpoint passed 281 Python tests and 158 JavaScript tests, plus lint, type checking, contract checks, the production build and Bandit. Chromium desktop and mobile smoke tests passed 46 checks and skipped two live Keycloak tests. A separate live Chromium walkthrough and backend tests exercised tenant isolation, legal holds, immediate removal from API views, opt-in expiry and storage deletion retry with synthetic fixtures, PostgreSQL 18, private SeaweedFS and ClamAV. Docker Compose and live identity remain blocked. The [erasure runbook](../database/DATA_LIFECYCLE.md#run-platform-erasure) documents operating the queue.

The quarantine reconciliation checkpoint passed `python scripts/dev.py check --skip-compose` on Windows with disposable PostgreSQL 18, authenticated SeaweedFS 4.59 and ClamAV 1.5.4 using a benign fixture signature. The check covered 273 Python tests, 156 JavaScript tests, contracts, lint, type checking, the production build and repository validation. The Bandit scan and command-line dry run passed separately. Coverage includes migration upgrade and downgrade, restricted-case upload, checksum mismatch, retry and maintenance-role permissions. The [storage runbook](../../infrastructure/storage/README.md#reconcile-quarantine-copies) describes the operator command.

The following results are for the approved foundation on 2026-12-29. "Sandbox" is the hosted Linux session.

| Check | Command | Environment | Result |
| --- | --- | --- | --- |
| Python tests with PostgreSQL 17 | `TEST_DATABASE_URL=… uv run --frozen pytest -q` | Sandbox | Passed: 236 |
| Python tests without a database | `uv run --frozen pytest -q` | Sandbox | Passed: 214, skipped: 22 (need a database) |
| TypeScript unit tests | `npm test` | Sandbox | Passed: 135 (frontend 9, API client 6, design system 48, contracts 72) |
| Lint, format, types, frontend build | `python scripts/dev.py lint`, `typecheck`, `npm run build` | Sandbox | Passed |
| Generated files, links, structure, secrets, compose configuration | `python scripts/dev.py validate` | Sandbox | Passed |
| Browser tests, 18 routes, desktop and phone, backend unreachable | `npm run e2e -w @vaidya/frontend` | Sandbox | Passed: 44 |
| Browser tests against the running stack | Same, with `E2E_BASE_URL` | Sandbox, before the audit fixes | Passed: 44; not repeated after them |
| Image builds and full stack with the inference profile | `docker compose … up` | Sandbox, before the audit fixes, with a temporary base image that adds the proxy certificate | Passed |
| Same, unmodified files | `scripts/dev.py dev --profile inference`, then `health` | GitHub Actions | Passed |
| Readiness with Redis stopped | HTTP request | Sandbox | 503, liveness stayed 200 |
| Data survives `down` and `up` | PostgreSQL row, Redis key, Qdrant collection, stored object | Sandbox | Passed. Found and fixed: the first object write could hang |
| Bandit, pip-audit, npm audit | CI `security` job | Sandbox and GitHub Actions | Passed |

Not run: container image scanning, axe and screen-reader checks, load tests, GPU override, Keycloak sign-in, any model.

## Known gaps

See [BLOCKERS.md](BLOCKERS.md).
