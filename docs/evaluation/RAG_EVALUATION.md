# RAG Evaluation

Scope: E07–E10, E12 and their use in FR-0601 to FR-0703. **Not executed.** Thresholds: [AI_EVALUATION.md](AI_EVALUATION.md).

## Query set

Build at least 200 questions: guideline, drug safety, laboratory interpretation, trial evidence, conflicting evidence, and at least 20% with **no answer in the corpus**. Each stores judged passage ids and the corpus snapshot. Two people judge relevance; report agreement.

## Stage metrics

| Stage | Metric | Failure it exposes |
| --- | --- | --- |
| Query decomposition | Sub-question coverage | Missing part of a question |
| Dense, sparse separately | Recall@20 | One retriever adds nothing |
| Fusion | Recall@20 against the best single retriever | Fusion hurts |
| Reranking | nDCG@10 | Relevant passage pushed down |
| Citation integrity | Verbatim match, source exists | SAFE-05 |
| Entailment | Per-claim F1 against human labels | Relevant but not supporting |
| Answer | Statements supported / statements made | Hallucination |
| Abstention | Correct refusal on unanswerable questions; wrong refusal on answerable ones | SAFE-04 set too loose or tight |

## Required ablations

Dense only, sparse only, fusion, fusion with reranking; general-purpose against biomedical embedding. Keep a component only if its gain is outside the confidence interval.

## Special checks

- Retracted sources are never returned as support.
- A passage containing instructions behaves like any other passage (SEC-12).
- Both sides are returned for questions built around real disagreement (SAFE-06).
- The relevance floor for SAFE-04 is chosen on the development split and then frozen.
