# Vaidya AI platform audit

## Release verdict

**Phase 1 is incomplete and is not ready for an integrated release.** The branch adds a research workspace and case-management slice to the approved foundation. Medical analysis, review and exports require additional platform and intelligence work.

## Routes

| Route | Status | Verified or remaining behavior |
| --- | --- | --- |
| `/` | WORKING | Public product introduction, capability states and sign-in entry |
| `/login` | PARTIAL | Provider redirect and failure views. Live Keycloak remains unverified |
| `/onboarding` | PARTIAL | Session, workspace creation and sign-out connected. Preference and acknowledgment persistence and invitations remain |
| `/dashboard` | PARTIAL | Platform readiness, capabilities and session status. Operational case, review and usage metrics remain |
| `/cases` | PARTIAL | Tenant case list, creation, pagination and filters over loaded records. Artifact and analysis integration remains |
| `/cases/[id]` | PARTIAL | Case read, edit, close and archive. Artifacts, findings, review and reports remain |
| `/documents` | SCAFFOLDED | Availability state. Uploads, PDF viewing and source-linked extraction remain |
| `/imaging` | SCAFFOLDED | Availability state. Viewer, modality eligibility and live inference remain |
| `/claims` | SCAFFOLDED | Availability state. Claim submission, verification and citations remain |
| `/research` | SCAFFOLDED | Availability state. Retrieval and evidence comparison remain |
| `/multimodal` | SCAFFOLDED | Availability state. Artifact selection, fusion and review remain |
| `/timeline` | SCAFFOLDED | Availability state. Persistence, comparisons and charts remain |
| `/evidence` | SCAFFOLDED | Availability state. Graph data and explorer remain |
| `/workflows` | SCAFFOLDED | Availability state. Job progress, trace and controls remain |
| `/reviews` | SCAFFOLDED | Availability state. Reviewer queue and decisions remain |
| `/reports` | SCAFFOLDED | Availability state. Versioned reports, PDF and JSON downloads remain |
| `/settings` | SCAFFOLDED | Availability state. Preferences, policies and retention controls remain |
| `/admin` | SCAFFOLDED | Availability state. Admin audit API exists. Admin UI and member and policy management remain |

## API, database and security

The canonical [OpenAPI spec](../api/openapi.yaml) marks 17 of 60 operations implemented across health and capability discovery, OIDC login and sessions, workspace management, case management and audit retrieval. This checkpoint adds 14 operations. The platform uses the repository's workspace-scoped case routes.

Alembic revisions `0002`–`0004` add persisted OIDC attempts and sessions, workspace RLS and retry records, and cases with tenant-qualified ownership. Workspace and case writes emit identifier-only audit events in the business transaction. Role denials and cross-tenant probing are tested. Session and CSRF checks run on the backend. Browser requests use an allowlisted same-origin gateway. Request logging uses route templates and correlation IDs.

Remaining security work includes comprehensive permission coverage, restricted case membership, login and request rate limiting, durable retention and erasure, scanning and object-storage access controls, and production infrastructure hardening. Creation retry responses have a replay window, but expired rows still require a maintenance job.

## Workflows and dependencies

- PostgreSQL-backed HTTP tests cover workspace creation and replay, case creation, closing and archive, stale write rejection, audit retrieval and tenant isolation. Identity and CSRF are overridden in the workspace and case API tests.
- A Chromium smoke against the production-built frontend, actual FastAPI process and disposable PostgreSQL passed workspace creation, case creation, editing, closing and archiving, then logout and HTTP 401 on the revoked session. The smoke started with a pre-issued synthetic session, so live provider sign-in is separate evidence.
- The OIDC integration exercises the real application and PostgreSQL with a fixture identity provider. The real-provider browser test requires a configured synthetic Keycloak user.
- Current directory sorting and search operate on loaded records. Restricted case access, end-to-end clinician review and exports are pending.
- Artifact upload and retrieval, durable jobs, SSE, worker readiness, intelligence result persistence and the studios remain open. The [integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md) identifies Claude Code dependencies and the checks needed before enabling inference.
- Production readiness is unverified. Required evidence includes clean Compose startup, live OIDC, storage and worker probes, dependency and image scanning, screen-reader and load checks, and the requirements in the [release quality gates](../evaluation/RELEASE_QUALITY_GATES.md).

## Test evidence

| Check | Command | Result |
| --- | --- | --- |
| Python suites, OpenAPI drift and migrations | `pytest -q --basetemp .venv/phase1-pytest` with `TEST_DATABASE_URL` set to disposable PostgreSQL 18 | 257 passed |
| JavaScript workspace suites | `npm test` | 149 passed, including 23 frontend tests, 48 token contrast checks and 72 shared contract tests |
| Static checks | `ruff check .`, `ruff format --check .`, `mypy`, `bandit -q -r backend/app`, `npm run lint`, `npm run typecheck` | Passed |
| Production frontend | `npm run build` and `npm run build -w @vaidya/frontend -- --webpack` | Both passed. The Turbopack retry ran with local loopback access |
| Chromium smoke and keyboard checks | `npm run e2e -w @vaidya/frontend` with the repository-pinned browser | 46 passed across desktop and mobile. Two real Keycloak tests skipped. The route smoke suite exercises backend-unavailable views |
| Generated files, links, structure and secret scan | `python scripts/dev.py validate --skip-compose` | Passed after re-running the scanner with its Windows-normalized baseline. The branch retains the original repository baseline |
| Dependency advisories | `pip-audit --disable-pip` on the uv lock export and `npm audit --audit-level=high` | No known vulnerabilities reported |
| Docker Compose startup | `python scripts/dev.py dev --profile identity` | Blocked. Docker was unavailable on the Windows verification host |

## Local setup

Use Python 3.11, uv, a supported Node version and Docker Compose. Keep test data synthetic or licensed and de-identified. From the repository root run `python scripts/dev.py setup`, then `python scripts/dev.py dev --profile identity`. Setup generates the separate runtime database password and adds it to existing local environment files if missing. The migration job runs with the owner role and provisions a non-owner login for the API. Run `python scripts/dev.py health` and follow the [identity setup](../../infrastructure/auth/README.md) to create a synthetic Keycloak account. Open `http://localhost:3000/login`. Deployment and backup requirements are in the [deployment architecture](../architecture/DEPLOYMENT_ARCHITECTURE.md) and [migration strategy](../database/MIGRATION_STRATEGY.md).
