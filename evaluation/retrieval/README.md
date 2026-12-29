# Retrieval Evaluation

**Status: PLANNED.** Covers E07–E10. Input: judged queries (DS-03) and a corpus snapshot id. Output: Recall@20, nDCG@10, abstention quality and the ablations in [RAG_EVALUATION.md](../../docs/evaluation/RAG_EVALUATION.md). First task: 200 judged questions, 20% unanswerable.

## Smoke run

`uv run --frozen python evaluation/retrieval/run.py` measures recall@3, MRR and abstention on a tiny invented corpus and emits an `EvaluationResult`. It checks that the code path works, not retrieval quality, and does not satisfy the task above.
