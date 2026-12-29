<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E18 Contradiction Detection Engine

Find and preserve disagreements between observations, modalities, time points and literature.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1002, SAFE-06 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalClaim`, `EvidenceChunk` |
| Output | `EngineResult` carrying `Contradiction` |
| Dependencies | E16, E17, E19 |
| Models | nli-entailment |

## Operations

- `detect_clinical`: Rule-based conflicts between observations.
- `detect_literature`: Conflicting evidence for one claim.

## Responsibilities

- Assertion and value conflicts
- Temporal impossibilities
- Cross-modal conflicts
- Stance conflicts

## Not responsible for

- Choosing a winner
- Deleting a member

## Workflow

1. Pair candidates by concept
2. Apply deterministic rules
3. Apply stance model to literature
4. Emit UNRESOLVED contradictions

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Stance model missing | `MODEL_UNAVAILABLE` | SAFE-01 | Rule results returned as PARTIAL; literature check reported as not performed. |

## Ready when

- Rule set versioned

## Security

- Members must share a workspace

## Safety

- Conflicts are preserved (SAFE-06)
- "No contradiction found" states which checks ran

## Metrics

- Recall on seeded contradictions (primary)
- Precision

## Acceptance criteria

- All seeded rule-type conflicts are found
- Output always has at least two members

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
