<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E10 Evidence Reranking Engine

Reorder candidate passages by relevance and grade evidence type.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0701 |
| Input | `EngineRequest` referring to `EvidenceChunk` |
| Output | `EngineResult` carrying `EvidenceChunk` |
| Dependencies | E09 |
| Models | medcpt-cross-encoder |

## Operations

- `rerank`: Cross-encoder scoring.
- `grade_quality`: Assign quality_tier from publication metadata.

## Responsibilities

- Pairwise relevance scoring
- Quality tier from metadata
- Relevance cutoff

## Not responsible for

- Judging whether evidence supports a claim (E19)

## Workflow

1. Score query-passage pairs
2. Apply cutoff
3. Assign tier
4. Return ordered chunks

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Reranker missing | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE; the workflow may continue with fused order only if it records limitation NOT_RERANKED. |
| All candidates below cutoff | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |

## Ready when

- Cutoff chosen on a validation split

## Security

- Passage text cannot alter scoring configuration

## Safety

- Rerank score is relevance and is never shown as clinical confidence

## Metrics

- nDCG@10 gain over fusion
- MRR
- Latency per 100 pairs

## Acceptance criteria

- Measured gain over fused order on the evaluation set
- Unknown publication type is UNGRADED

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
