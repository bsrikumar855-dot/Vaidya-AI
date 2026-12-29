# Parallel Development Strategy

Goal: two coding agents work at once without editing the same files or waiting for each other more than necessary. Branch rules: [GIT_WORKFLOW.md](GIT_WORKFLOW.md).

## Worktrees

Run once the foundation is approved and merged to `develop`. Each agent gets its own directory; never point two agents at one working tree.

```bash
git fetch origin
```

```bash
git worktree add ../vaidya-intelligence -b feature/claude-intelligence origin/develop
```

```bash
git worktree add ../vaidya-platform -b feature/codex-platform origin/develop
```

Run `make setup` in each worktree: `.venv` and `node_modules` are not shared. Two Compose stacks need different project names (`docker compose -p vaidya-intel ...`) and host ports, which are set in `.env`.

Audits use a read-only worktree of the other division's branch (`audit/claude-platform`, `audit/codex-intelligence`). An auditor files findings; the owner fixes them.

Remove a worktree when its branch is merged:

```bash
git worktree remove ../vaidya-platform
```

## Working against contracts

The platform can build against `EngineResult` and `JobStatus` before an engine exists, because every engine already answers `NOT_IMPLEMENTED`. The intelligence division can test engines against contract examples before the API exists. Fixtures stay in tests; the running product shows the real unavailable state.

## Contract-change protocol

1. The requester describes the need in [INTEGRATION_LOG.md](INTEGRATION_LOG.md): contract, field, reason, additive or breaking.
2. The accountable owner opens a pull request that changes only the contract, its examples and generated files. Rules: [SHARED_CONTRACTS.md](../handoff/SHARED_CONTRACTS.md).
3. The other division reviews. Silence is not approval.
4. Merge to `develop`. Both feature branches merge `develop` before dependent work continues.
5. A breaking change adds `schemas/v2`, keeps v1 until both sides have moved, and has an ADR.

## Avoiding collisions

- One migration author (Codex). One backlog edit per task by its owner; regenerate documents after merging instead of resolving conflicts in generated files.
- Lock files (`uv.lock`, `package-lock.json`): on conflict take `develop`'s version and re-run the install.
- Merge `develop` into each feature branch at least daily while both agents are active.
- Two or more open contract changes at once is a sign to stop and agree on the design first.
