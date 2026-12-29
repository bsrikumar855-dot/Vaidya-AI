# ADR-0007: Qdrant for retrieval indexes

## Status

Accepted on 2026-12-29.

## Context

Hybrid retrieval needs dense and sparse vectors with filtering.

## Decision

Qdrant stores embeddings and filter fields keyed by `EvidenceChunk` id. It holds no authoritative or patient record and can be rebuilt from PostgreSQL.

## Alternatives

- pgvector: one fewer service, and the fallback if scale stays small.
- OpenSearch: heavier to operate.

## Rationale

Native dense and sparse search and fusion.

## Consequences

- Index and database can diverge, so a rebuild job is required.
- Collections are versioned by embedding model.
- Phase 0 only checks that the service is reachable.

## Review conditions

The corpus stays small enough for pgvector, or evaluation shows no gain.
