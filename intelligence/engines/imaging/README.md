<!-- GENERATED from intelligence/registry/engines.yaml by scripts/validation/generate_registry_docs.py. Do not edit. -->

# E06 Medical Imaging Engine

Run registered, task-specific imaging models and return their outputs as reviewable observations.

| | |
| --- | --- |
| Status | `SCAFFOLDED`: adapter returns `NOT_IMPLEMENTED`; no functionality exists |
| Owner / release | claude-code / V1 |
| Requirements | FR-0501, FR-0502, FR-0505, FR-0506, FR-0507, SAFE-01, SAFE-02, SEC-11 |
| Input | `EngineRequest` referring to `Artifact`, `ModelManifest` |
| Output | `EngineResult` carrying `ClinicalObservation`, `ModelRun` |
| Dependencies | E01, E02, E14, model-service, object storage |
| Models | torchxrayvision-densenet121-res224-all, medsam-vit-b |

## Operations

- `check_suitability`: View, quality and modality checks.
- `classify_image`: Per-label model scores.
- `segment_image`: Masks (V2).

## Responsibilities

- Suitability gate
- Request to model-service
- Score to observation mapping
- Model provenance

## Not responsible for

- Diagnosis
- Interpreting images with a general vision-language model
- Heatmaps (E21)

## Workflow

1. Validate modality and view
2. Resolve manifest
3. Verify checksum
4. Run isolated inference
5. Validate output shape and range
6. Map to observations with limitations

## Failure modes

| When | Error code | Rule | Behaviour |
| --- | --- | --- | --- |
| Checkpoint missing | `MODEL_UNAVAILABLE` | SAFE-01 | Return UNAVAILABLE with no findings. |
| Modality or view unsupported | `UNSUPPORTED_MODALITY` | SAFE-02 | Reject input. |
| Checksum differs from manifest | `MODEL_CHECKSUM_MISMATCH` | - | Refuse to load. |
| NaN, wrong shape or out-of-range scores | `MODEL_OUTPUT_INVALID` | SAFE-11 | Discard output. |

## Ready when

- Manifest AVAILABLE with verified licence and checksum
- Preprocessing parity test passes
- Evaluation recorded

## Security

- Model worker has no internet egress
- Checkpoints loaded with weights-only deserialization

## Safety

- Raw scores are labelled as uncalibrated and never called probability of disease
- All findings require review

## Metrics

- AUROC and AUPRC per label with confidence interval
- Sensitivity at fixed specificity
- Suitability false-accept rate

## Acceptance criteria

- Removing the checkpoint yields MODEL_UNAVAILABLE
- Non-chest and non-image inputs are rejected
- Results are reproducible for a fixed input and version

## Implementing it

This directory holds no code yet. Replace the not-implemented adapter in [intelligence/contracts](../../contracts) once the readiness conditions and tests exist. All engine specifications: [ENGINE_REGISTRY.md](../../../docs/intelligence/ENGINE_REGISTRY.md).
