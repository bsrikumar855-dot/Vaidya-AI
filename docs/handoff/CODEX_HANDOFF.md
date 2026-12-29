# Codex Handoff — Platform Division

**Gate:** start after `FOUNDATION-009`. Common rules: [AGENTS.md](../../AGENTS.md).

## Scope

Frontend, backend, database, identity, isolation, files, jobs, infrastructure, CI, integration and end-to-end tests, review and report interfaces. Paths: [OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md). You are accountable for `docs/api/` and `docs/database/`, with Claude Code consulted.

## What exists

The first Phase 1 checkpoint adds OIDC sessions, workspaces, tenant-scoped case operations and an audit API. The [current status](../development/CODEX_IMPLEMENTATION_STATUS.md) and [platform audit](../audits/PLATFORM_AUDIT_REPORT.md) describe working flows, partial coverage and the next dependencies. The list below describes the original foundation handoff.

- FastAPI skeleton in `backend/app/`: configuration, errors, correlation ids, logs, health and capabilities.
- Foundation migration in `backend/migrations/`; the target schema is documentation.
- Next.js shell in `frontend/` with tokens and a development-state page per route.
- Compose stack, developer commands and CI.
- No sign-in, authorization, cases, uploads, jobs or data screens.

## Read first

[openapi.yaml](../api/openapi.yaml) · [API_CONTRACTS](../api/API_CONTRACTS.md) · [DATABASE_SCHEMA](../database/DATABASE_SCHEMA.md) · [AUTHORIZATION_MATRIX](../security/AUTHORIZATION_MATRIX.md) · [SECURITY_POLICY](../security/SECURITY_POLICY.md) · [PAGE_SPECIFICATIONS](../frontend/PAGE_SPECIFICATIONS.md) · [DESIGN_SYSTEM](../frontend/DESIGN_SYSTEM.md)

## First tasks, in order

1. `BACKEND-001` — OIDC sign-in. `FRONTEND-001` can run beside it.
2. `BACKEND-002` — workspaces and roles.
3. `BACKEND-003` — row-level security. No case data is stored before this passes.
4. `BACKEND-004` — audit log.
5. `BACKEND-020` — ADR for the four record types without a table, then `BACKEND-009` — intelligence tables. Claude Code waits for this one.
6. `BACKEND-005` — cases, then `INTEGRATION-001` — generated API client.
7. `BACKEND-006` with `SECURITY-002` — uploads and scanning.
8. `BACKEND-007`, `BACKEND-008` — jobs, events and cancellation.
9. `FRONTEND-002`, `FRONTEND-003` — onboarding and case workspace.
10. `INTEGRATION-002` with Claude Code — workers call engines.

`SECURITY-001`, `BACKEND-010` and `FRONTEND-004` complete P1. Continue with P2 in [MASTER_BACKLOG.md](../development/MASTER_BACKLOG.md).

## Traps

- Engines answer `NOT_IMPLEMENTED` for now. Show that state; do not add sample results.
- `COMPLETED` can be reached only through `VERIFYING` and `AWAITING_REVIEW`, and does not mean approved.
- The database owner role bypasses row-level security by default. The application needs its own role.
- TypeScript stays on 6.0.x because typescript-eslint supports nothing newer yet.
- MinIO images are no longer on Docker Hub; the stack uses SeaweedFS.
- Validate engine output again in the worker before storing it.
