# TorchXRayVision DenseNet-121 (`densenet121-res224-all`)

Status: candidate, `UNAVAILABLE`. Nothing has been downloaded, converted or evaluated. Used by E06 for FR-0502.

**Intended use:** per-label scores for frontal chest X-rays in research and education, always reviewed by a person.
**Not for:** clinical decisions, other body regions or modalities, lateral or paediatric images until evaluated.

## Verified at the source on 2026-12-29

| Fact | Value | Source |
| --- | --- | --- |
| Code licence | Apache-2.0 | [LICENSE on `main`](https://github.com/mlmed/torchxrayvision/blob/main/LICENSE) |
| Weight licence | "CC-BY", linked to `creativecommons.org/licenses/by/4.0`, for `xrv.models` and `xrv.autoencoders`; baseline models differ | Same file |
| Licence history | The maintainer states the weight licence was recently specified (2026-12-15) | [Issue 206](https://github.com/mlmed/torchxrayvision/issues/206) |
| Checkpoint | `nih-pc-chex-mimic_ch-google-openi-kaggle-densenet121-d121-tw-lr001-rot45-tr15-sc15-seed0-best.pt`, release `v1` | `torchxrayvision/models.py` |
| Size | 28,382,008 bytes (about 27 MiB), from the `Content-Length` of a header-only request | Release asset |
| Labels | 18, order copied into `model-service/app/inference.py` | `models.py` |
| Training data named upstream | NIH, PadChest, CheXpert, MIMIC-CXR, Google, OpenI, RSNA | `models.py` |
| File format | Loaded upstream with `torch.load(..., weights_only=False)`, a pickle that can run code | `models.py` |
| Input | 224 x 224, one channel, centre crop, `(2 * x / maxval - 1) * 1024` | `utils.py`, `datasets.py` |
| Upstream output | Sigmoid, then rescaled around per-label operating points (`op_norm`) | `models.py` |

The older `master` branch and the PyPI 1.5.7 wheel carry a licence file **without** the weight statement. Cite the `main` file and keep a copy with the approval.

## Not verified

- Whether the terms of the training datasets (CheXpert, MIMIC-CXR, PadChest and others have their own agreements) restrict use of the derived weights.
- That the `main` licence statement covers this `v1` asset in the owner's judgement.
- Checksum: it can only be computed from a downloaded file.
- Parity of our PIL bilinear preprocessing with upstream's resize.
- Performance, calibration and subgroup behaviour. No evaluation has been run and no number is claimed.

## Proposed download (not performed; needs owner approval)

1. Accept the licence (attribution required) and the training-data question above.
2. Download the single asset above (28.4 MB) once, in an isolated environment without credentials, and record its SHA-256.
3. Export it there to ONNX, outputting plain sigmoid scores **without** `op_norm`. Loading the pickle needs PyTorch and `torchxrayvision`, neither of which is a project dependency.
4. Compare ONNX and upstream outputs on fixed synthetic inputs.
5. Put the file at `$MODEL_WEIGHTS_DIR/torchxrayvision-densenet121-res224-all.onnx`. The manifest checksum is that of the ONNX file; record the `.pt` checksum too.
6. Complete the other steps in [MODEL_REGISTRY.md](../intelligence/MODEL_REGISTRY.md) before `AVAILABLE`.

## Risks

Public chest X-ray labels are commonly derived automatically from reports, so label noise is likely. Models of this kind can rely on site or device cues. The `-all` weights have seen most public datasets, so those cannot be an independent test set. "Not detected" is not "normal".
