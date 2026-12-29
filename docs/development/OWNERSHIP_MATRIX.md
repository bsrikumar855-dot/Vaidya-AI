# Ownership Matrix

One accountable owner per path. "Consulted" must review before merge. GitHub enforcement waits for real accounts (see [CODEOWNERS](../../CODEOWNERS)).

## Divisions

| Path | Accountable | Consulted |
| --- | --- | --- |
| `intelligence/`, `model-service/`, `knowledge/`, `datasets/`, `evaluation/` | Claude Code | — |
| `docs/intelligence/`, `docs/model-cards/`, `docs/evaluation/` | Claude Code | Codex for release gates |
| `frontend/`, `packages/design-system/`, `docs/frontend/` | Codex | — |
| `backend/`, `packages/api-client/` | Codex | Claude Code for `backend/app/workers` |
| `infrastructure/`, `scripts/`, `.github/`, `tests/`, Compose files, `Makefile`, root tool configuration | Codex | Claude Code when inference is affected |

## Shared artifacts

| Artifact | Accountable | Consulted |
| --- | --- | --- |
| `docs/product/`, release scope, licence, provider policy | Repository owner | Both |
| `packages/shared-contracts/` | Claude Code | Codex, mandatory |
| `docs/api/` | Codex | Claude Code, mandatory |
| `docs/database/`, `backend/migrations/` | Codex | Claude Code for run, evidence and claim tables |
| `docs/architecture/`, `docs/decisions/` | Author of the change; owner accepts | Both |
| `docs/security/` | Codex | Claude Code for medical safety and prompt injection |
| `docs/development/backlog.yaml` | Each division for its own tasks | Other division when a dependency moves |
| `AGENTS.md`, `docs/handoff/` | Claude Code | Codex |

## Lead for shared tasks

| Task | Lead |
| --- | --- |
| `FOUNDATION-009`, `INTEGRATION-006`, `INTEGRATION-007` | Repository owner decides; Claude Code prepares AI evidence, Codex platform evidence |
| `INTEGRATION-002` | Codex: worker side; Claude Code supplies the runner it calls |
| `INTEGRATION-003`, `INTEGRATION-004`, `INTEGRATION-005` | Codex |
| `SECURITY-007` | Codex |

## Conflicts

If a change needs both sides, land the contract first, then each side separately. If ownership is unclear, record the question in [INTEGRATION_LOG.md](INTEGRATION_LOG.md) and ask the owner; do not edit in the meantime.

Runtime agents `A01`–`A08` are product code and own nothing here.
