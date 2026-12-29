<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E17 Longitudinal Intelligence Engine

Order observations in time and compare those that are truly comparable.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0901, FR-0902 |
| Input | `EngineRequest` referring to `ClinicalObservation` |
| Output | `EngineResult` carrying `ClinicalObservation` |
| Dependencies | E05, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `build_timeline`: Ordered events.
- `compare_series`: Change between comparable measurements.

## Responsibilities

- Date resolution
- Comparability check
- Absolute and relative change
- Gap reporting

## Not responsible for

- Prognosis or forecasting
- Declaring a change clinically significant

## Workflow

1. Collect by code
2. Check unit and method
3. Order by observed_at
4. Compute change
5. List undated items

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Units or codes not comparable | `VALIDATION_FAILED` | - | Show side by side without a computed change. |

## Ready when

- Normalization output available

## Security

- Case-scoped queries only

## Safety

- Upload time is never substituted for observation time
- Reference range differences between laboratories are shown

## Metrics

- Ordering accuracy
- Change arithmetic exactness
- Incomparable-pair detection recall

## Acceptance criteria

- Mixed-unit fixtures never yield a wrong change
- Undated observations are listed separately

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
