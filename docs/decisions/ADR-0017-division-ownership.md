# ADR-0017: Claude Code and Codex ownership

## Status

Accepted on 2026-12-29.

## Context

Two coding systems will work at the same time.

## Decision

Claude Code owns intelligence, model-service, knowledge, datasets and evaluation; Codex owns frontend, backend, infrastructure and scripts. Shared artifacts have one accountable owner each ([OWNERSHIP_MATRIX.md](../development/OWNERSHIP_MATRIX.md)).

## Alternatives

- Split by feature: both edit every layer.
- No ownership: conflicts and duplicated work.

## Rationale

The split follows the one narrow seam, S4 in [INTEGRATION_ARCHITECTURE.md](../architecture/INTEGRATION_ARCHITECTURE.md).

## Consequences

- End-to-end features need coordination.
- Ownership is by documented path until GitHub identities are supplied.

## Review conditions

One division repeatedly waits on the other, or team membership changes.
