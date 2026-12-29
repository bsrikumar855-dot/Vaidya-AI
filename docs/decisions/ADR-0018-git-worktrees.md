# ADR-0018: Worktree-based parallel development

## Status

Accepted on 2026-12-29.

## Context

Parallel agents in one checkout overwrite each other.

## Decision

Each coding system uses its own worktree and branch and integrates by pull request into `develop`. Shared contract changes merge first. No force-push. Procedure: [GIT_WORKFLOW.md](../development/GIT_WORKFLOW.md).

## Alternatives

- Separate clones: works, duplicates objects and drifts more easily.
- Shared checkout: unsafe.

## Rationale

Cheap isolation with a common object store.

## Consequences

- Each worktree needs its own environments and ports.
- Phase 0 used the branch assigned to its session rather than `chore/phase-0-foundation`.

## Review conditions

Integration conflicts remain frequent.
