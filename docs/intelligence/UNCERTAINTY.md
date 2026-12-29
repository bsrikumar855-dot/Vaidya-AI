# Uncertainty

Design for E20 (FR-1303, SAFE-08). Status: NOT_STARTED.

**Default: `confidence` is null.** A number appears only with a method that produced it.

| Source | Allowed in `Confidence` | Condition |
| --- | --- | --- |
| Calibrated model probability | Yes, `calibrated: true` | `evaluation_reference` to a calibration result on suitable data |
| Raw model output | Yes, `calibrated: false` | Shown as "uncalibrated model score" |
| OCR recognizer score | No | Used only to set `readability` |
| Retrieval or rerank score | No | Ordering only |
| Language model saying "90 % sure" | Never | — |
| Agreement between agents or repeated samples | No, until a study supports it | May trigger review |

## Kinds of uncertainty to state in words

- **Input**: unreadable region, low resolution, missing date.
- **Model**: outside the evaluated population, modality or label set.
- **Evidence**: few, old, indirect or conflicting studies; sources not searched.
- **Coverage**: optional steps that were skipped.

Each becomes a `Limitation` with a stable code and a plain sentence. Codes in use are listed next to the engine that emits them in the [engine registry](ENGINE_REGISTRY.md).

## Calibration

Fit on a validation split, report expected calibration error, Brier score and a reliability diagram on a separate test split, overall and by subgroup. Calibration belongs to one model version, preprocessing and population; a change in any of them returns the value to `calibrated: false`.

## Abstention

Abstaining is a valid result, reported as `ABSTAINED`, not an error. Evaluation reports coverage against error rate, so that abstaining on everything does not look like success. Thresholds are versioned with the safety policy.

Interface rule: never use a percentage, gauge or green colour for an uncalibrated score.
