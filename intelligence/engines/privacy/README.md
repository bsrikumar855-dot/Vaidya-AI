<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E02 Privacy Engine

Detect and remove direct identifiers before content reaches models, indexes or external providers.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0302, SEC-07, SEC-10, NFR-05 |
| Input | `EngineRequest` referring to `Artifact` |
| Output | `EngineResult` carrying `Artifact` |
| Dependencies | E01, object storage |
| Models | none (deterministic) |

## Operations

- `scan_identifiers`: Locate direct identifiers in text and DICOM metadata.
- `redact`: Write a redacted derivative artifact.
- `classify`: Propose a data_classification for the artifact.

## Responsibilities

- Identifier detection in text and DICOM tags
- Burned-in annotation detection for images
- Redacted derivative creation with lineage
- Provider eligibility signal

## Not responsible for

- Legal determination that data is de-identified
- Access control (platform)
- Retention jobs (platform)

## Workflow

1. Extract candidate text and tags
2. Apply pattern and NER detectors
3. Merge spans
4. Redact to a new artifact
5. Propose classification for policy check

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Detector is not loaded | `ENGINE_UNAVAILABLE` | - | Artifact stays UNCLASSIFIED and blocked from external providers. |
| Residual identifier risk above policy | `SAFETY_BLOCKED` | - | Stop the workflow before any model call. |

## Ready when

- Detector configuration version pinned
- Recall evaluated on a synthetic identifier corpus

## Security

- Log counts and span types only, never matched text
- Redaction map is stored encrypted or not at all

## Safety

- Fails closed
- No claim of complete de-identification

## Metrics

- Identifier recall by type (primary)
- Precision
- DICOM tag coverage

## Acceptance criteria

- All seeded synthetic identifiers in the regression set are detected or the run fails
- UNCLASSIFIED content never reaches an external provider

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
