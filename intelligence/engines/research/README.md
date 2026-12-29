<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E07 Medical Research Engine

Query approved literature and reference sources and return source records with provenance.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701, FR-0703 |
| Input | `EngineRequest` referring to `AnalysisRequest` |
| Output | `EngineResult` carrying `EvidenceSource` |
| Dependencies | knowledge connectors, Redis |
| Models | none (deterministic) |

## Operations

- `search_sources`: Search approved connectors.
- `fetch_source`: Fetch one record with version and licence.

## Responsibilities

- Connector selection
- Query translation per source
- Rate-limit compliance
- Result de-duplication

## Not responsible for

- Open web search
- Indexing (E08)
- Answer synthesis

## Workflow

1. Build source-specific query
2. Call connector
3. Normalize identifiers
4. De-duplicate
5. Return sources

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Source API fails or throttles | `PROVIDER_ERROR` | - | Retry with backoff, then PARTIAL naming the missing source. |
| No records found | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |

## Ready when

- At least one connector approved in the source registry

## Security

- Egress allow-list limited to approved hosts
- Queries must not contain subject pseudonyms or identifiers

## Safety

- Retracted sources are flagged and excluded from support

## Metrics

- Recall@k on a curated question set
- Duplicate rate
- Connector success rate

## Acceptance criteria

- Every result has a resolvable identifier and retrieval time
- Connector outage is visible in the result

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
