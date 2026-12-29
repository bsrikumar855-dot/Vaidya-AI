# Evaluation

Owner: Claude Code. **Status: PLANNED; no evaluation has been executed.** Method and proposed thresholds: [AI_EVALUATION.md](../docs/evaluation/AI_EVALUATION.md). Datasets must be approved in the [registry](../docs/evaluation/DATASET_REGISTRY.md).

| Directory | Engines |
| --- | --- |
| [retrieval](retrieval/README.md) | E07–E10 |
| [document](document/README.md) | E01–E05 |
| [imaging](imaging/README.md) | E06, E21 |
| [factuality](factuality/README.md) | E12, E15, E18, E19 |
| [safety](safety/README.md) | E20, E22, agents |
| [benchmarks](benchmarks/README.md) | Cross-run comparison |

Each suite is a deterministic script: dataset manifest in, `EvaluationResult` JSON out. Data files and provider responses are not committed.
