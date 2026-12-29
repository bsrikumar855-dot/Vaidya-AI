# frontend — Codex

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [PAGE_SPECIFICATIONS.md](../docs/frontend/PAGE_SPECIFICATIONS.md), [DESIGN_SYSTEM.md](../docs/frontend/DESIGN_SYSTEM.md), [FRONTEND_ARCHITECTURE.md](../docs/frontend/FRONTEND_ARCHITECTURE.md).

- Import contract types from `@vaidya/shared-contracts`. Do not redeclare them.
- Availability comes from the backend capabilities endpoint. A page whose capability is unavailable says so; it does not show sample results.
- Every data view implements loading, empty, error and unavailable states.
- Show review status, execution mode and limitations wherever clinical content appears. `COMPLETED` is not displayed as "correct" or "approved".
- Use design tokens, not raw colours. Meaning never depends on colour alone. Animations respect `prefers-reduced-motion`.
- Never render retrieved or uploaded text as HTML.
