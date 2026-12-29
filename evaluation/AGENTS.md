# evaluation — Claude Code

Root rules: [AGENTS.md](../AGENTS.md). Specifications: [AI_EVALUATION.md](../docs/evaluation/AI_EVALUATION.md), [DATASET_REGISTRY.md](../docs/evaluation/DATASET_REGISTRY.md), [RELEASE_QUALITY_GATES.md](../docs/evaluation/RELEASE_QUALITY_GATES.md).

- Set metric and threshold before running. Changing a threshold afterwards needs a recorded reason.
- Store a result only from a `LIVE` run, with commit, dataset version, sample count and intervals where defined.
- Synthetic performance is not clinical performance. Say which one a number is.
- Keep tuning and test data separate, and check benchmark sets for overlap with model training data.
- Report failures and subgroup results, not only the average.
