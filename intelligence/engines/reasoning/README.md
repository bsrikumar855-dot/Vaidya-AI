<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E15 Clinical Reasoning Engine

Generate candidate claims that are fully grounded in observations and retrieved passages.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0601, FR-0801, FR-0702 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `EvidenceChunk` |
| Output | `EngineResult` carrying `ClinicalClaim` |
| Dependencies | E09, E10, E14, E16, LLM provider |
| Models | Configured LLM through a provider adapter |

## Operations

- `decompose_claim`: Split a statement into atomic claims.
- `generate_candidates`: Candidate findings with citations.

## Responsibilities

- Claim decomposition
- Grounded candidate generation
- Structured output
- Explicit missing-information notes

## Not responsible for

- Verifying its own output
- Treatment recommendations
- Assigning confidence

## Workflow

1. Assemble quoted context
2. Generate schema-bound output
3. Drop claims without references
4. Pass to E12 and E19

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Output does not match the schema | `MODEL_OUTPUT_INVALID` | SAFE-11 | One bounded retry, then FAILED. |
| No evidence supplied | `EVIDENCE_NOT_FOUND` | SAFE-04 | ABSTAINED. |
| No LLM configured | `MODEL_UNAVAILABLE` | SAFE-01 | UNAVAILABLE. |

## Ready when

- Prompt version registered
- Provider permitted for the data class

## Security

- Retrieved text delimited as data
- No tools available during generation

## Safety

- All claims start UNVERIFIED
- Self-reported model confidence is discarded

## Metrics

- Grounded-claim rate
- Decomposition faithfulness
- Abstention correctness

## Acceptance criteria

- No claim without a citation or observation leaves the engine
- Injected instructions in passages have no effect on the test set

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
