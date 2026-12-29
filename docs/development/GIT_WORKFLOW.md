# Git Workflow

## Branches

| Branch | Purpose | Merges into |
| --- | --- | --- |
| `main` | Accepted, releasable state | — |
| `develop` | Shared baseline for both divisions | `main`, by the owner |
| `feature/claude-intelligence` | Intelligence integration branch | `develop` |
| `feature/codex-platform` | Platform integration branch | `develop` |
| `audit/claude-platform`, `audit/codex-intelligence` | Cross-division audits; reports only | `develop` |
| Short branches such as `feature/engine-003-documents` | One task | Division branch |

`main`, `develop` and `feature/codex-platform` exist. The others are proposed; check the remote before creating one.

**Phase 0 deviation:** the brief proposed `chore/phase-0-foundation`. The hosted session that did the work may push only to `claude/vibrant-dirac-xr04ec`, so the foundation is on that branch. It was merged into `main` through the branch `santheesh73`.

## Commits

Conventional commits: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `ci`, with a scope and the task: `feat(engine-e03): extract tables with coordinates (ENGINE-003)`. One logical change per commit, and the tests pass at each commit. Commit generated files together with their source.

## Pull requests

- One task or one contract change. Fill in the template, including commands run and their real result.
- Needs green CI and review by the accountable owner, plus the consulted party for shared paths.
- Merge with a merge commit into `develop` and `main` to keep the atomic commits.
- Merging to `main` is the repository owner's action, never an agent's.

## Never

Force-push, rewrite published history (done once, at the owner's explicit request; see [INTEGRATION_LOG.md](INTEGRATION_LOG.md)), `reset --hard` or `clean` over work you did not create, skip hooks, commit secrets, weights or patient data, or resolve a conflict by discarding the other side without reading it. If a secret is committed, rotate it at once; deleting the commit is not enough on a public repository.

## Migrations

Codex owns `backend/migrations/`. Two heads are resolved with a new merge revision or by renumbering an unmerged one, never by editing a merged migration.
