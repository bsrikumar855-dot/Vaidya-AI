<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E14 Dynamic Model Routing Engine

Select a permitted model or provider for a task and record why.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1302, SEC-07, SAFE-01 |
| Input | `EngineRequest` referring to `EngineRequest`, `ModelManifest` |
| Output | `EngineResult` carrying `ModelManifest` |
| Dependencies | model registry |
| Models | none (deterministic) |

## Operations

- `select_model`: Resolve task to a ModelReference.

## Responsibilities

- Policy
- data class and capability matching
- Cost estimate
- Decision record

## Not responsible for

- Running models
- Falling back to an unlisted model

## Workflow

1. Filter by task and modality
2. Filter by data class and workspace policy
3. Filter by readiness
4. Choose by configured order
5. Record decision

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| No candidate remains | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE listing the unmet conditions. |
| External provider not permitted for the data class | `FORBIDDEN` | - | Candidate removed; never downgraded silently. |

## Ready when

- Policy file valid
- At least one manifest loaded

## Security

- External providers off by default

## Safety

- A configured alternative is a visible decision with its own provenance
- Generator and verifier are routed separately

## Metrics

- Policy violation count (must be zero)
- Routing decision coverage in traces

## Acceptance criteria

- UNCLASSIFIED data never selects an external provider
- Every decision is reproducible from its record

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
