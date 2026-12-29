# ADR-0006: PostgreSQL as authoritative storage

## Status

Accepted on 2026-12-29.

## Context

Findings, reviews and audit records need transactions, constraints and isolation.

## Decision

PostgreSQL 17 holds every authoritative record, including job state, checkpoints and the evidence graph. Row-level security backs workspace isolation.

## Alternatives

- Document database: weaker relational integrity.
- Neo4j for the graph: a second authority without a proven query need.

## Rationale

One transactional source simplifies recovery, isolation and audit.

## Consequences

- Deep graph traversals use recursive queries.
- Every tenant table carries `workspace_id`.
- Only foundation tables are migrated in Phase 0.

## Review conditions

Measured graph queries miss their target, which would justify Neo4j as a projection, not an authority.
