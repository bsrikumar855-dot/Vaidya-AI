# backend — Codex

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [openapi.yaml](../docs/api/openapi.yaml), [DATABASE_SCHEMA.md](../docs/database/DATABASE_SCHEMA.md), [AUTHORIZATION_MATRIX.md](../docs/security/AUTHORIZATION_MATRIX.md).

- Layers: `api` → `services` → `repositories` → `database`. Routers hold no business logic; only repositories write SQL.
- Implementing an endpoint includes changing its `x-implementation-status` in `openapi.yaml`. Do not expose planned endpoints.
- Every tenant query is scoped to a workspace, and a test proves another workspace is refused.
- Return errors as the shared error body with a code from [ERROR_CODES.md](../docs/api/ERROR_CODES.md).
- Move job state only through `vaidya_contracts.assert_transition`.
- Write the audit event in the same transaction as the change. Log identifiers, never content.
- Migrations are forward-only once merged and need a tested downgrade before that. One migration author at a time.
