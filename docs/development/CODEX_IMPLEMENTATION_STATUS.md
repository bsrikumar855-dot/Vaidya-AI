# Codex platform implementation status

Phase 1 checkpoint on `feature/codex-platform`, based on owner-approved foundation `4130adc4476090da5d320e02ae9dc05c49936ae9`. Task acceptance and requirement IDs are tracked in the [master backlog](MASTER_BACKLOG.md). The [platform audit](../audits/PLATFORM_AUDIT_REPORT.md) records route and verification coverage.

| Task | Status | Delivered | Remaining |
| --- | --- | --- | --- |
| BACKEND-001 · FR-0101, SEC-01 | PARTIAL | OIDC code flow with PKCE, verified ID tokens, revocable opaque sessions, CSRF checks, audit events and local Keycloak realm | Run the real provider browser flow and complete operational rate limiting |
| BACKEND-002 · FR-0102, FR-0104, SEC-02 | PARTIAL | Workspace creation and management, in-app invitations tied to a verified OIDC identity, role updates and revocation. Concurrent owner changes preserve an active owner | Retention-aware workspace deletion and permission tests for upcoming endpoints |
| BACKEND-003 · FR-0103, SEC-03, SAFE-09 | PARTIAL | Workspace and restricted-case row-level security, scoped retry responses, audited overrides and denials, a non-owner runtime login | Full-stack Compose verification and isolation tests for upcoming resources |
| BACKEND-004 · SEC-09, SAFE-09 | WORKING | Contract-validated write path for authentication, workspace and case events, append-only enforcement, and a tenant-scoped query API for owners and admins | Retention and operator access depend on later data-lifecycle work |
| BACKEND-005 · FR-0301 | PARTIAL | Create, list, read, edit, close and archive pseudonymous cases, with optimistic concurrency and restricted-case access management | Erasure lifecycle and archived-case refusal in the future analysis workflows |
| BACKEND-006 · FR-0302, SEC-04 | PARTIAL | Bounded artifact intake, private quarantine, signed bucket checks, case-authorized downloads and reconciliation of redundant staging keys for accepted uploads | DICOM, erasure, untracked object reconciliation and full deployment evidence |
| SECURITY-002 · SEC-04 | PARTIAL | Private ClamAV streaming scan and fail-closed status. Real daemon verified with a benign fixture signature | Production signature deployment, background scanning and expiry of pending or rejected objects |
| BACKEND-020 · FR-1101, FR-1102, SAFE-10 | PARTIAL | Proposed durable execution schema in [ADR-0021](../decisions/ADR-0021-durable-execution-records.md) | Owner decision, cross-division review and accepted migration |
| FRONTEND-001 · NFR-03 | WORKING | Native form controls and accessible state and provenance components, both themes, and keyboard shell tests | Broader visualizations and studio-specific components follow their own tasks |
| FRONTEND-002 · FR-0101, FR-0102 | PARTIAL | Landing, login and onboarding with workspace creation, invitation acceptance and sign-out | Live provider journey and saved preferences |
| FRONTEND-003 · FR-0301, FR-0302 | PARTIAL | Case directory and detail with case edits, restricted access management, and upload and download controls | Processing events and a full live-provider journey |
| FRONTEND-004 · FR-0104 | PARTIAL | Administration lists members and supports creating and revoking invitations, managing roles and removing members | Settings, policy controls and remaining administration views |
| FRONTEND-015 · FR-0201 | PARTIAL | Dashboard displays platform readiness and sign-in state | Case activity, pending reviews, usage and live workflows |

API contract and implementation markers live in [OpenAPI](../api/openapi.yaml). PostgreSQL migrations and operating instructions are in the [platform audit](../audits/PLATFORM_AUDIT_REPORT.md). Intelligence availability and dependencies are in the [platform integration guide](../handoff/PLATFORM_INTEGRATION_GUIDE.md).
