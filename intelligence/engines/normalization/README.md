<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E05 Clinical Normalization Engine

Map names and units to standard codes so that observations can be compared.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0404, FR-0901 |
| Input | `EngineRequest` referring to `ClinicalObservation`, `ClinicalEntity` |
| Output | `EngineResult` carrying `ClinicalObservation`, `ClinicalEntity` |
| Dependencies | E03, E04, PostgreSQL |
| Models | none (deterministic) |

## Operations

- `map_codes`: Candidate LOINC, RxNorm or other codes.
- `normalize_units`: UCUM parsing and conversion.

## Responsibilities

- Code candidate generation
- UCUM parsing
- Dimension-safe conversion
- Ambiguity reporting

## Not responsible for

- Altering the source value
- Distributing licensed terminologies

## Workflow

1. Clean label
2. Look up exact then synonym matches
3. Check specimen and unit compatibility
4. Convert unit
5. Emit code or null

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Several codes remain plausible | `VALIDATION_FAILED` | - | Leave code null and add limitation AMBIGUOUS_CODE; run is PARTIAL. |
| Terminology tables not loaded | `DEPENDENCY_UNAVAILABLE` | - | Return UNAVAILABLE. |

## Ready when

- Terminology version and licence recorded
- UCUM test vectors pass

## Security

- Terminology files verified by checksum

## Safety

- Original value and unit always kept
- No conversion that needs molar mass unless the analyte is unambiguous

## Metrics

- Top-1 code accuracy
- Ambiguity precision
- Unit conversion error (must be zero on vectors)

## Acceptance criteria

- All unit vectors convert exactly within stated precision
- Ambiguous labels return null

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
