<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E23 Evaluation Engine

Run reproducible evaluations and record results that gate capability release.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | NFR-06 |
| Input | `EngineRequest` referring to `ModelManifest`, `EngineRequest` |
| Output | `EngineResult` carrying `EvaluationResult` |
| Dependencies | dataset registry |
| Models | none (deterministic) |

## Operations

- `run_evaluation`: Execute a registered evaluation.
- `compare_runs`: Regression against a baseline.

## Responsibilities

- Dataset version checks
- Metric computation with intervals
- Threshold comparison
- Result record

## Not responsible for

- Defining clinical validity
- Producing results from FIXTURE runs

## Workflow

1. Verify dataset licence and hash
2. Execute LIVE runs
3. Compute metrics
4. Compare threshold
5. Persist with git revision

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Dataset missing or hash differs | `DEPENDENCY_UNAVAILABLE` | - | No result recorded. |
| Any sample ran as FIXTURE | `VALIDATION_FAILED` | - | Discard run. |

## Ready when

- Dataset manifest approved
- Clean git revision

## Security

- Datasets stay outside the repository unless synthetic

## Safety

- Sample size and dataset kind are always reported

## Metrics

- Reproducibility of repeated runs
- Share of V1 capabilities with a result

## Acceptance criteria

- Same revision and dataset reproduce metrics within the stated tolerance

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
