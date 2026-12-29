<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E09 Hybrid RAG Engine

Retrieve candidate evidence with dense and sparse search and fuse the rankings.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701, FR-0702, SAFE-04 |
| Input | `EngineRequest` referring to `ClinicalClaim`, `AnalysisRequest` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E08, Qdrant, PostgreSQL |
| Models | medcpt-query-encoder |

## Operations

- `decompose_query`: Sub-queries and entities.
- `retrieve`: Dense plus sparse search with reciprocal rank fusion.

## Responsibilities

- Query decomposition and expansion
- Dense and sparse retrieval
- Reciprocal rank fusion
- Metadata filters

## Not responsible for

- Final ranking (E10)
- Writing answers (E15)
- Citation checks (E12)

## Workflow

1. Decompose
2. Expand with recorded synonyms
3. Search dense and sparse
4. Fuse ranks
5. Return with ranks and query text

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Nothing retrieved | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED; the workflow must not answer from model memory. |
| One retriever down | `DEPENDENCY_UNAVAILABLE` | - | PARTIAL with a limitation naming the missing retriever. |

## Ready when

- Collection exists and matches the encoder version
- Index not empty

## Security

- Passages are passed on as quoted data
- Tenant content uses a separate workspace-filtered collection

## Safety

- Expansion terms are recorded so a reviewer can see what was searched

## Metrics

- Recall@20
- nDCG@10
- Empty-result correctness on unanswerable questions

## Acceptance criteria

- Hybrid beats each single retriever on the evaluation set or the ADR is revisited
- Empty index abstains

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
