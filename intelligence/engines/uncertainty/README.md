<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E20 Uncertainty Engine

Report measured uncertainty where calibration exists and null everywhere else.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-1303, SAFE-08 |
| Input | `EngineRequest` referring to `ModelRun`, `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalObservation` |
| Dependencies | E06, E23 |
| Models | none (deterministic) |

## Operations

- `calibrate`: Apply a fitted calibration map.
- `assess`: Attach confidence or limitation.

## Responsibilities

- Calibration maps bound to a model version
- Out-of-distribution signal
- Limitation codes

## Not responsible for

- Inventing scores
- Combining unrelated scores

## Workflow

1. Find calibration for exact model version
2. Apply or set null
3. Add limitations

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| No calibration for the version | `ENGINE_UNAVAILABLE` | SAFE-08 | Confidence null with limitation UNCALIBRATED. |

## Ready when

- Calibration fitted on held-out data with an EvaluationResult id

## Security

- Calibration files checksum-verified

## Safety

- LLM self-reported confidence is not an accepted method

## Metrics

- Expected calibration error
- Brier score
- OOD AUROC

## Acceptance criteria

- Unknown model version always yields null
- Calibrated values cite evaluation_reference

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
