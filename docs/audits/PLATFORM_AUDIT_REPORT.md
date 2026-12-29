# Vaidya AI platform audit

## Release verdict

**Phase 1 remains incomplete.** The branch supports workspace and case management, private artifact uploads, and authorized downloads. Medical analysis, clinical review and exports require additional platform and intelligence work before an integrated release.

## Routes

| Route | Status | Verified or remaining behavior |
| --- | --- | --- |
| `/` | WORKING | Public product introduction, capability states and sign-in entry |
| `/login` | PARTIAL | Provider redirect and failure views. Live Keycloak remains unverified |
| `/onboarding` | PARTIAL | Session, workspace creation, invitation acceptance and sign-out. Preference and acknowledgment persistence remain |
| `/dashboard` | PARTIAL | Platform readiness, capabilities and session status. Operational case, review and usage metrics remain |
| `/cases` | PARTIAL | Tenant case list, creation, pagination and filters over loaded records. Artifact and analysis integration remains |
| `/cases/[id]` | PARTIAL | Case read, edit, close, archive, access management, and artifact upload and download. Findings, review and reports remain |
| `/documents` | SCAFFOLDED | Availability state. Case artifact upload is available in case detail. PDF viewing and source-linked extraction remain |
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
| `/admin` | PARTIAL | Member listing, invitation and role management, and removal. Audit UI and policy management remain |

## API, database and security

The canonical [OpenAPI spec](../api/openapi.yaml) includes case and artifact erasure requests and legal-hold endpoints in addition to artifact listing, metadata lookup, upload and download.

Alembic revision `0005` adds pending invitations, case access lists and access-controlled case creation responses. Workspace and case writes emit identifier-only audit events in the business transaction. PostgreSQL tests cover concurrent last-owner protection, case visibility through a non-owner database role, cached response denial and downgrade protection for restricted cases. Session and CSRF checks run on the backend, and browser requests use an allowlisted same-origin gateway.

Revision `0006` puts artifact metadata under the same parent-case visibility policy. Uploads are bounded, hashed and stored in private quarantine. An available scanner must return clean before eligible files can be accepted. Download requests recheck case access and return attachments with private caching disabled. Readiness probes bucket permissions with signed S3 requests.

Revision `0007` provides operator-driven reconciliation for redundant quarantine copies of accepted uploads. The test uses a restricted case and deliberately corrupts the accepted object while retaining its expected metadata. Cleanup preserves the quarantine bytes until valid accepted content is restored. [Cleanup runbook](../../infrastructure/storage/README.md#reconcile-quarantine-copies)

Revision `0008` adds a workspace-scoped platform erasure queue, owner-managed legal holds and opt-in quarantine expiry. The maintenance command verifies that both private keys are absent before clearing filenames and completing an artifact tombstone. Case completion also clears the original title and pseudonym, access list and cached creation responses. [Erasure runbook](../database/DATA_LIFECYCLE.md#run-platform-erasure)

Remaining security work includes endpoint permission coverage as new resources ship, login and request rate limiting, durable retention and erasure, production scanner and storage configuration, and privacy processing. Expired invitations, retry responses and abandoned quarantine objects require maintenance.

## Workflows and dependencies

- PostgreSQL-backed HTTP tests cover workspace creation and replay, case creation, closing and archive, stale write rejection, audit retrieval and tenant isolation. Identity and CSRF are overridden in the workspace and case API tests.
- A Chromium smoke against the production-built frontend, actual FastAPI process and disposable PostgreSQL passed workspace creation, case creation, editing, closing and archiving, then logout and HTTP 401 on the revoked session. The smoke started with a pre-issued synthetic session, so live provider sign-in is separate evidence.
- A separate Chromium workflow with two pre-issued synthetic sessions verified creating and accepting an invitation, rejecting acceptance without CSRF, editing a member's role, denying and granting restricted case access, and revoking access on member removal. It used the production build, FastAPI and PostgreSQL with the non-owner runtime login.
- The OIDC integration exercises the real application and PostgreSQL with a fixture identity provider. The real-provider browser test requires a configured synthetic Keycloak user.
- Current directory sorting and search operate on loaded records. End-to-end clinician review and exports are pending.
- A Chromium workflow uploaded an 11 MiB synthetic PDF through the production-built Next.js gateway, scanned it, downloaded it byte for byte with a second account, and received HTTP 404 on the same URL after case access was revoked. The accounts used pre-issued synthetic sessions.
- A separate live Chromium walkthrough used a pre-issued synthetic owner session, the production frontend and a disposable backend. A legal hold blocked artifact erasure. After release, the artifact and case returned HTTP 404 as soon as their requests were accepted. Running the maintenance command then confirmed storage deletion and case completion.
- Durable jobs, SSE, worker readiness, intelligence result persistence and the studios remain open. The [integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md) identifies Claude Code dependencies and the checks needed before enabling inference.
- Production readiness is unverified. Required evidence includes clean Compose startup, live OIDC, storage and worker probes, dependency and image scanning, screen-reader and load checks, and the requirements in the [release quality gates](../evaluation/RELEASE_QUALITY_GATES.md).

## Test evidence

| Check | Command | Result |
| --- | --- | --- |
| Python suites, OpenAPI drift and migrations | `pytest` with disposable PostgreSQL 18, `TEST_S3_*` and `TEST_CLAMD_*` configured | 272 passed |
| JavaScript workspace suites | `npm test` | 156 passed, including 30 frontend tests, 48 token contrast checks and 72 shared contract tests |
| Static checks | `ruff check .`, `ruff format --check .`, `mypy`, `bandit -q -r backend/app`, `npm run lint`, `npm run typecheck` | Passed |
| Production frontend | `npm run build` | Passed with Turbopack |
| Chromium smoke and keyboard checks | `npm run e2e -w @vaidya/frontend` with the repository-pinned browser | 46 passed across desktop and mobile. Two real Keycloak tests skipped. The route smoke suite exercises backend-unavailable views |
| Generated files, links, structure and secret scan | `python scripts/dev.py validate --skip-compose` | Passed on Windows. The branch retains the repository secret-scan baseline |
| Storage and scanning | Signed canary, `backend/tests/test_artifacts.py` and the Chromium transfer | SeaweedFS 4.59 passed signed write, read, delete and permission checks. ClamAV 1.5.4 passed clean and rejected uploads using a benign fixture signature |
| Dependency advisories | `pip-audit --disable-pip` on the uv lock export | No known vulnerabilities reported. JavaScript lockfile unchanged |
| Docker Compose startup | `python scripts/dev.py dev --profile identity` | Blocked. Docker was unavailable on the Windows verification host |

## Local setup

Use Python 3.11, uv, a supported Node version and Docker Compose. Keep test data synthetic or licensed and de-identified. From the repository root run `python scripts/dev.py setup`, then `python scripts/dev.py dev --profile identity`. Setup generates the separate runtime database password and adds it to existing local environment files if missing. The migration job runs with the owner role and provisions a non-owner login for the API. Run `python scripts/dev.py health` and follow the [identity setup](../../infrastructure/auth/README.md) to create a synthetic Keycloak account. Open `http://localhost:3000/login`. Deployment and backup requirements are in the [deployment architecture](../architecture/DEPLOYMENT_ARCHITECTURE.md) and [migration strategy](../database/MIGRATION_STRATEGY.md).

Owners and administrators create invitations from **Administration**. Invitees sign in with the provider's verified email and open **Workspace setup** to accept. Use **Manage case access** on a case detail page to grant or revoke access.

Use **Artifacts** on the case detail page to upload a PDF, PNG or JPEG. Only accepted items offer a download. See [object storage setup and signed canary](../../infrastructure/storage/README.md) for scanner and bucket configuration.
