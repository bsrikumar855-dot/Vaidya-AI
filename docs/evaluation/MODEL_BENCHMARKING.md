# Model Benchmarking

**No model has been benchmarked.** Published results from a model's authors are background, never evidence for `WORKING`.

## Order of checks

1. **Licence**: code, weights and training data each verified. Stop here if any is unclear.
2. **Integrity**: checkpoint source and SHA-256 recorded in the manifest.
3. **Reproduction**: preprocessing matches the model's documentation; a reference input gives the documented output.
4. **Internal test**: performance on a held-out set not used in training. Check patient overlap with the model's training data and report it.
5. **External test**: a dataset from another source.
6. **Robustness**: rotation, laterality flip, crop, compression, wrong view, wrong modality.
7. **Resources**: latency p50/p95, peak memory, CPU and GPU.

## V1 chest X-ray report

- AUROC and average precision per finding with 95% intervals; sensitivity and specificity at one pre-registered operating point.
- Expected calibration error and a reliability curve. If uncalibrated, output confidence is null (SAFE-08).
- Results by view, sex, age band and source where labels permit; the largest gap is reported even when small samples make it uncertain.
- Label quality: many public chest X-ray labels are mined from reports by NLP, so agreement with them is not agreement with a radiologist.
- Out-of-distribution rejection rate for non-chest and non-X-ray images. Proposed threshold: ≥ 0.99 rejected.

Proposed enablement rule for a finding: lower 95% bound of external AUROC ≥ 0.80 and at least 100 positive cases. Findings that miss it are hidden, not shown with a warning. This is an engineering floor for research display, not clinical adequacy.

## Record

Results go to `EvaluationResult`, a model card in `docs/model-cards/`, and the manifest's `evaluation_result_ids`. The contract rejects a `WORKING` manifest without a result.
