<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E16 Multimodal Fusion Engine

Link observations from documents, images and research that refer to the same clinical concept.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0801, FR-0802 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalEntity` |
| Output | `EngineResult` carrying `ClinicalClaim` |
| Dependencies | E04, E05, E06, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `link_observations`: Group related observations.
- `summarize_links`: Structured agreement and disagreement.

## Responsibilities

- Concept and anatomy alignment
- Temporal window checks
- Agreement status
- Source preservation

## Not responsible for

- Averaging scores into one confidence
- Resolving disagreement

## Workflow

1. Align by code
2. Align by curated concept map
3. Check time window
4. Emit links with all sources

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Only one modality present | `VALIDATION_FAILED` | - | Return single-modality observations unchanged with limitation SINGLE_MODALITY. |
| Upstream engine unavailable | `DEPENDENCY_UNAVAILABLE` | - | PARTIAL naming the missing modality. |

## Ready when

- Concept map version reviewed

## Security

- Inputs must share one workspace and case

## Safety

- Disagreement is passed to E18 and never hidden

## Metrics

- Link precision and recall on synthetic cases
- Source retention (must be 100%)

## Acceptance criteria

- Removing one modality is visible in the output
- No link crosses cases

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
