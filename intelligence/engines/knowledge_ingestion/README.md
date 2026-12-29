<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E08 Knowledge Ingestion Engine

Convert permitted source content into versioned chunks and retrieval indexes.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0703, SEC-12 |
| Input | `EngineRequest` referring to `EvidenceSource` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E07, PostgreSQL, Qdrant |
| Models | medcpt-article-encoder |

## Operations

- `ingest_source`: Chunk, embed and index one source.
- `refresh_source`: Detect new versions and retractions.
- `rebuild_index`: Recreate Qdrant from PostgreSQL.

## Responsibilities

- Licence gate
- Section-aware chunking
- Embedding
- Version and retraction updates
- Index rebuild

## Not responsible for

- Choosing sources
- Case documents (never mixed into the shared index)

## Workflow

1. Check licence
2. Parse sections
3. Chunk with offsets
4. Persist to PostgreSQL
5. Embed and upsert to Qdrant

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Licence unknown or disallows storage | `FORBIDDEN` | - | Store metadata only. |
| Embedding model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Persist chunks, leave them unindexed. |

## Ready when

- Embedding model and dimension pinned to the collection name
- Licence policy per source

## Security

- Strip active content
- Flag instruction-like text

## Safety

- Retraction status refreshed on schedule

## Metrics

- Chunk offset exactness
- Index and database count parity
- Refresh lag

## Acceptance criteria

- Index rebuilt from PostgreSQL returns identical ids
- Every chunk text matches its hash

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
