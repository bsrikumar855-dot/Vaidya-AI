# Codex platform implementation status

Phase 1 checkpoint on `feature/codex-platform`, based on owner-approved foundation `4130adc4476090da5d320e02ae9dc05c49936ae9`. Task acceptance and requirement IDs are tracked in the [master backlog](MASTER_BACKLOG.md). The [platform audit](../audits/PLATFORM_AUDIT_REPORT.md) records route and verification coverage.

| Task | Status | Delivered | Remaining |
| --- | --- | --- | --- |
| BACKEND-001 · FR-0101, SEC-01 | PARTIAL | OIDC code flow with PKCE, verified ID tokens, revocable opaque sessions, CSRF checks, audit events and local Keycloak realm | Run the real provider browser flow and complete operational rate limiting |
| BACKEND-002 · FR-0102, SEC-02 | PARTIAL | List, create, read and rename a workspace. Creation assigns ownership atomically. Reads require active membership and renaming requires owner or admin | Invitations, role administration, last-owner protection, full role/action tests and retention-aware workspace deletion |
| BACKEND-003 · FR-0103, SEC-03, SAFE-09 | PARTIAL | Workspace and case row-level security, denial auditing, tenant-local transactions and a non-owner Compose runtime login | Restricted case access lists, full-stack Compose verification and isolation tests for future resources |
| BACKEND-004 · SEC-09, SAFE-09 | WORKING | Contract-validated write path for authentication, workspace and case events, append-only enforcement, and a tenant-scoped query API for owners and admins | Retention and operator access depend on later data-lifecycle work |
| BACKEND-005 · FR-0301 | PARTIAL | Create, list, read, edit, close and archive pseudonymous cases, optimistic concurrency and a tenant-scoped pseudonym constraint | Restricted access and erasure lifecycle. Analysis workflows must enforce their own archived-case refusal once available |
| BACKEND-020 · FR-1101, FR-1102, SAFE-10 | PARTIAL | Proposed durable execution schema in [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) | Owner decision, cross-division review and accepted migration |
| FRONTEND-001 · NFR-03 | WORKING | Native form controls and accessible state and provenance components, both themes, and keyboard shell tests | Broader visualizations and studio-specific components follow their own tasks |
| FRONTEND-002 · FR-0101, FR-0102 | PARTIAL | Landing, login and onboarding connected through the same-origin gateway, workspace creation and sign-out | Live provider journey, saved preferences and invitations |
| FRONTEND-003 · FR-0301, FR-0302 | PARTIAL | Case directory and detail with real create, read, edit and archive operations, search and filters over loaded pages, and a passing browser case lifecycle using a pre-issued session | Uploads, processing events and a combined live-provider journey |
| FRONTEND-015 · FR-0201 | PARTIAL | Dashboard displays platform readiness and sign-in state | Case activity, pending reviews, usage and live workflows |

API contract and implementation markers live in [OpenAPI](../api/openapi.yaml). PostgreSQL migrations and operating instructions are in the [platform audit](../audits/PLATFORM_AUDIT_REPORT.md). Intelligence availability and dependencies are in the [platform integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md).
