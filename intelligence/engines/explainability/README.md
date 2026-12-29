<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E21 Explainability Engine

Produce documented explanation artifacts for model outputs and evidence chains.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0503, FR-0405 |
| Input | `EngineRequest` referring to `ModelRun`, `Artifact` |
| Output | `EngineResult` carrying `Artifact` |
| Dependencies | E06, E11, model-service, object storage |
| Models | none (deterministic) |

## Operations

- `saliency_map`: Class activation map for a supported model.
- `evidence_trace`: Readable chain from finding to source.

## Responsibilities

- Method selection per architecture
- Map artifact with method metadata
- Evidence trace assembly

## Not responsible for

- Claiming causality or lesion localization
- Post-hoc rationales from an LLM

## Workflow

1. Check model supports the method
2. Compute map
3. Store as EXPLAINABILITY_MAP
4. Attach limitation text

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Model architecture unsupported | `ENGINE_UNAVAILABLE` | - | No map; the finding is shown without one. |
| Source model run failed | `DEPENDENCY_UNAVAILABLE` | - | Refuse to explain. |

## Ready when

- Sanity checks pass for the method and model pair

## Security

- Maps inherit the source artifact's workspace and classification

## Safety

- Every map is shown with NOT_LOCALIZATION limitation

## Metrics

- Parameter randomization sanity check
- Pointing game where boxes exist

## Acceptance criteria

- Randomized weights change the map
- No map exists without a successful LIVE model run

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
