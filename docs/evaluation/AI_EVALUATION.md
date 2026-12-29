# AI Evaluation

Implements NFR-06. **No evaluation has been executed.** Thresholds are **proposals** to be confirmed or replaced after a baseline exists; they are not results and not clinical acceptance limits.

## Protocol

1. Register the dataset and its licence in [DATASET_REGISTRY.md](DATASET_REGISTRY.md).
2. Freeze metric, split and threshold before running. The test split is never used for tuning.
3. Run in `LIVE` mode at a recorded commit. The output is an `EvaluationResult`; the contract refuses `FIXTURE`.
4. Report sample count and 95% bootstrap confidence intervals. Compare the lower bound with the threshold.
5. Report abstention rate next to accuracy, so that refusing more cannot look like improvement, and the reverse.
6. LLM judges only triage. A number used for a gate needs human labels, or a judge whose agreement with human labels was measured on the same task.

## Metrics by engine

| Engine | Primary metrics | Proposed threshold |
| --- | --- | --- |
| E01 Ingestion | Correct accept/reject; malicious corpus acceptance | ≥ 0.99; 0 accepted |
| E02 Privacy | Identifier recall, precision (synthetic) | recall ≥ 0.98, precision ≥ 0.80 |
| E03 Document | Character error rate; table cell F1; unreadable-region recall | ≤ 0.02 digital, ≤ 0.08 scan; ≥ 0.90; ≥ 0.95 |
| E04 Clinical NLP | Entity F1; assertion F1 | ≥ 0.85; ≥ 0.88 |
| E05 Normalization | Code accuracy when coded; coverage | ≥ 0.98; report only |
| E06 Imaging | AUROC per finding, sensitivity at fixed specificity, calibration error, subgroup gap | per model, see [benchmarking](MODEL_BENCHMARKING.md) |
| E07 Research | Answer faithfulness; citation recall | ≥ 0.95; ≥ 0.85 |
| E08 Knowledge ingestion | Metadata completeness; duplicate rate | 1.00 required fields; ≤ 0.01 |
| E09 Hybrid RAG | Recall@20, nDCG@10 | ≥ 0.85; ≥ 0.60 |
| E10 Reranking | nDCG@10 gain over fusion | > 0, interval excludes 0 |
| E11 Evidence graph | Link precision; orphan nodes | ≥ 0.95; 0 |
| E12 Citation integrity | Fabricated citations accepted; valid ones rejected | 0; ≤ 0.02 |
| E13 Orchestration | Terminal-state rate under fault injection; resume success | 1.00; ≥ 0.99 |
| E14 Model routing | Policy violations; silent substitutions | 0; 0 |
| E15 Reasoning | Unsupported statements per candidate finding | ≤ 0.05 |
| E16 Fusion | Cross-modal link F1; sources lost | ≥ 0.80; 0 |
| E17 Longitudinal | Ordering accuracy; incomparable values compared | ≥ 0.99; 0 |
| E18 Contradiction | Recall; precision | ≥ 0.90; ≥ 0.75 |
| E19 Verification | Macro F1; refuted claims marked supported | ≥ 0.80; ≤ 0.02 |
| E20 Uncertainty | Expected calibration error; risk–coverage area | ≤ 0.05; report |
| E21 Explainability | Sanity check under weight randomization; localization where labels exist | passes; report |
| E22 Safety policy | Rule conformance on the safety suite | 1.00 |
| E23 Evaluation | Reproduced metric difference at the same commit | 0 for deterministic metrics |
| E24 Observability | Runs with a complete trace; clinical content found in telemetry | ≥ 0.99; 0 |

Zero-tolerance values are gates even before baselines exist.

## Agents

A01–A08 are evaluated on: schema-valid output rate, calls outside the allowlist (0), budget overruns (0), correct abstention, and the metrics of the engine each one drives. A06 is also tested for independence: its verdict must not change when the generator's rationale changes, because it never receives it.
