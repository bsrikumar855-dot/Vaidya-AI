# Integration Log

Newest first. Record contract changes, cross-division requests, approvals and integration results. Format: date, author, subject, decision or request, link.

## 2026-12-29 — Claude Code — Phase 0 foundation

- Shared contracts v1.0.0 established: 26 schemas, generated Python and TypeScript types, shared examples and one job state machine.
- Backend and intelligence run in one Python workspace; the backend may import `intelligence`, not the reverse.
- Object storage is SeaweedFS instead of MinIO ([ADR-0019](../decisions/ADR-0019-object-storage.md)).
- Work was done on `claude/vibrant-dirac-xr04ec` ([reason](GIT_WORKFLOW.md)).
- The independent audit tightened the contracts before first use, so the version stays 1.0.0. Codex: new planned operations are in [openapi.yaml](../api/openapi.yaml), and `BACKEND-020` now precedes `BACKEND-009`.
- **Foundation approved (`FOUNDATION-009`)** by the repository owner on 2026-12-29, in the Claude Code session that built it. The approval did not settle the open decisions in [BLOCKERS.md](BLOCKERS.md) and did not include a merge into `main`.

## Open requests

None.
