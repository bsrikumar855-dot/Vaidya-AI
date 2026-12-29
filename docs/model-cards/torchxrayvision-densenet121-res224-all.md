# TorchXRayVision DenseNet-121 (`densenet121-res224-all`)

Status: candidate, `UNAVAILABLE`. Used by E06 for FR-0502.

**Intended use:** per-label scores for frontal chest X-rays in research and education, always reviewed by a person.
**Not for:** clinical decisions, other body regions or modalities, lateral or paediatric images until evaluated.

## Verified on 2026-12-29

- The [upstream LICENSE file](https://github.com/mlmed/torchxrayvision/blob/master/LICENSE) states Apache-2.0 for the main library and CC-BY-4.0 for the main library's weights. Baseline models have their own licences.
- The upstream README shows input at 224x224 after center crop, scaled to [-1024, 1024].

## Not verified

- Terms of the training datasets and whether they limit use of derived weights.
- Checkpoint URL, version and checksum.
- Label definitions and which labels are meaningful for this checkpoint.
- Performance, calibration and subgroup behaviour. No evaluation has been run and no number is claimed.

## Risks

Public chest X-ray labels are commonly derived automatically from reports, so label noise is likely. Models of this kind can rely on site or device cues. A saliency map does not prove localization.

## Before use

Owner accepts the licences, checksum recorded, preprocessing parity test, evaluation on a permitted dataset with per-label intervals, suitability gate tested on non-chest images.
