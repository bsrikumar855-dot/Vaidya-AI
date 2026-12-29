# Medical Imaging

Design for E06 and A03 (FR-0501 to FR-0507). Status: NOT_STARTED; no checkpoint is installed, so every request must answer `MODEL_UNAVAILABLE`. Flow: [WF-06](../architecture/WORKFLOWS.md#wf-06-medical-image-inference). Models: [MODEL_REGISTRY.md](MODEL_REGISTRY.md).

## Scope by release

| Release | Modality | Tasks |
| --- | --- | --- |
| V1 | Chest X-ray, frontal view | Multi-label finding scores from one evaluated model |
| V2 | CT, MRI | Task-specific analysis and segmentation, including evaluated MedSAM use |
| V3 | Dermatology, pathology, other | To be selected after evaluation |

## Input suitability (before any inference)

1. DICOM: read `Modality`, `BodyPartExamined`, `ViewPosition`, `PhotometricInterpretation`, bit depth and pixel spacing. Accept `CR` and `DX` for V1.
2. PNG or JPEG: modality cannot be proven from metadata. Require the user's declaration and a view/modality check; without one, return a `MODALITY_UNVERIFIED` limitation.
3. Reject other modalities and lateral views with `UNSUPPORTED_MODALITY`; reject empty, cropped or low-resolution images with `VALIDATION_FAILED`.
4. E02 removes identifying tags and flags burned-in text before pixels leave the worker.

Tags can be wrong. A tag alone must never raise confidence in a result.

## V1 candidate: TorchXRayVision DenseNet

| Fact | Value | Basis |
| --- | --- | --- |
| Code licence | Apache-2.0 | Upstream `LICENSE`, read 2026-12-29 |
| Weight licence | CC BY 4.0 for `xrv.models` and `xrv.autoencoders`; `xrv.baseline_models` vary per model | Upstream `LICENSE`, read 2026-12-29 |
| Candidate weights | `densenet121-res224-all`, or a single-dataset variant | Upstream README |
| Input | One channel, centre crop, 224 × 224, scaled to [-1024, 1024] | Upstream README |
| Checksum | Pending | Must be computed from the approved file |
| Performance here | Not evaluated | — |

Open points before use:

- CC BY needs visible attribution.
- Weights were trained on datasets that include CheXpert, MIMIC-CXR and PadChest. Whether their agreements restrict the derived weights is a decision for the owner, recorded in [BLOCKERS.md](../development/BLOCKERS.md).
- `-all` weights have seen most public datasets, so those cannot serve as an independent test set.
- The library can download weights by itself. Our loader must read only a local file whose SHA-256 matches the manifest (SEC-11).

## Output rules

- One observation per label, `category: IMAGING`, with `model_run_id`. The score is stored as `confidence` with `calibrated: false` and method `model_sigmoid_output` until calibration is measured; otherwise null.
- `PRESENT` is not set from an arbitrary 0.5 cut-off. Thresholds come from evaluation; before that, use `POSSIBLE` or `UNKNOWN`.
- Labels outside the model's set are never produced. "Not detected" is not "normal".
- A03 may describe outputs but receives no pixels and cannot add findings.
- NaN, wrong shape or values outside range: `MODEL_OUTPUT_INVALID`.

## Isolation

Inference runs in `model-service` with read-only weights and no outbound network. The worker passes an artifact reference and model id; the service returns a `ModelRun` and output. CPU is acceptable for V1; measure latency before promising any.

## Enabling a model

Verified licence → checksum → manifest `AVAILABLE` → evaluation on an independent, approved dataset with per-label AUROC, sensitivity, specificity, calibration error and subgroup results → thresholds → model card → owner approval. See [MODEL_BENCHMARKING.md](../evaluation/MODEL_BENCHMARKING.md).
