# Codex platform implementation status

Phase 1 checkpoint on `feature/codex-platform`, based on owner-approved foundation `4130adc4476090da5d320e02ae9dc05c49936ae9`. Task acceptance and requirement IDs are tracked in the [master backlog](MASTER_BACKLOG.md). The [platform audit](../audits/PLATFORM_AUDIT_REPORT.md) records route and verification coverage.

The independent Phase 2 capabilities fix is on `feature/codex-phase2`. The API reports registry status and operation readiness with its current dependencies. Engine and agent execution remain unavailable through the API. All 92 platform API and OpenAPI contract tests passed locally. Worker integration follows ADR-0021 approval and the durable jobs and execution migrations.

The [platform completion checkpoint](../audits/PLATFORM_COMPLETION_CHECKPOINT.md) records the branch and release baseline. The [endpoint matrix](../audits/API_ENDPOINT_COVERAGE.md) reconciles the Master PRD with the combined candidate, including the new case restoration route. The [ADR-0021 review](../audits/DURABLE_EXECUTION_REVIEW.md) records pending transaction and recovery decisions.

| Task | Status | Delivered | Remaining |
| --- | --- | --- | --- |
| BACKEND-001 · FR-0101, SEC-01 | PARTIAL | OIDC code flow with PKCE, verified ID tokens, revocable opaque sessions, CSRF checks, audit events and local Keycloak realm | Run the real provider browser flow and complete operational rate limiting |
| BACKEND-002 · FR-0102, FR-0104, SEC-02 | PARTIAL | Workspace creation and management, in-app invitations tied to a verified OIDC identity, role updates and revocation. Concurrent owner changes preserve an active owner | Retention-aware workspace deletion and permission tests for upcoming endpoints |
| BACKEND-003 · FR-0103, SEC-03, SAFE-09 | PARTIAL | Workspace and restricted-case row-level security, scoped retry responses, audited overrides and denials, a non-owner runtime login | Full-stack Compose verification and isolation tests for upcoming resources |
| BACKEND-004 · SEC-09, SAFE-09 | WORKING | Contract-validated write path for authentication, workspace and case events, append-only enforcement, and a tenant-scoped query API for owners and admins | Retention and operator access depend on later data-lifecycle work |
| BACKEND-005 · FR-0301 | PARTIAL | Pseudonymous case management with restricted access, server-side search and status filtering, owner-managed holds, queued erasure and audited restoration of archived cases as open | Erasure and archived-case refusal in future analysis workflows |
| BACKEND-006 · FR-0302, SEC-04 | PARTIAL | Private intake, quarantine, downloads, duplicate staging cleanup and verified erasure of registered artifacts | DICOM, untracked object reconciliation and full deployment evidence |
| SECURITY-002 · SEC-04 | PARTIAL | Private ClamAV streaming scan and fail-closed status. Opt-in expiry of pending or rejected uploads | Production signatures, scheduled expiry and background scanning |
| SECURITY-001 · SEC-05 | PARTIAL | Ordinary API body limits, per-peer login and callback limits, and Redis budgets for authenticated users and workspaces | Production proxy trust, anonymous edge limits, real Redis deployment checks and future job submission limits |
| INTEGRATION-001 · NFR-08 | PARTIAL | Audited generator, served API snapshot and typed fetch requests | Land the first snapshot so hosted pull requests can compare revisions |
| SECURITY-005 · SEC-10 | PARTIAL | Platform erasure, holds, bounded sweeps, systemd timer templates and verified historical version deletion | Production activation, analysis stores and other data classes |
| DEVOPS-003 · NFR-04, SEC-08 | PARTIAL | Offline replay of platform tombstones and holds into a restored PostgreSQL and object-store pair | Backup capture and rotation, recovery without the newer source, Qdrant and a production drill |
| BACKEND-020 · FR-1101, FR-1102, SAFE-10 | PARTIAL | Proposed durable execution schema in [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) | Owner decision, cross-division review and accepted migration |
| FRONTEND-001 · NFR-03 | WORKING | Native form controls and accessible state and provenance components, both themes, and keyboard shell tests | Broader visualizations and studio-specific components follow their own tasks |
| FRONTEND-002 · FR-0101, FR-0102 | PARTIAL | Landing, login and onboarding with workspace creation, invitation acceptance and sign-out | Live provider journey and saved preferences |
| FRONTEND-003 · FR-0301, FR-0302 | PARTIAL | Case directory and detail with case edits, restricted access management, and upload and download controls | Processing events and a full live-provider journey |
| FRONTEND-004 · FR-0104 | PARTIAL | Administration lists members and supports creating and revoking invitations, managing roles and removing members | Settings, policy controls and remaining administration views |
| FRONTEND-015 · FR-0201 | PARTIAL | Dashboard displays platform readiness and sign-in state | Case activity, pending reviews, usage and live workflows |

API contract and implementation markers live in [OpenAPI](../api/openapi.yaml). PostgreSQL migrations and operating instructions are in the [platform audit](../audits/PLATFORM_AUDIT_REPORT.md). Intelligence availability and dependencies are in the [platform integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md).
