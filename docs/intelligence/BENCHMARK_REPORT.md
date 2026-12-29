# Intelligence benchmark report

Run 2026-12-29 on synthetic data written by the same project that wrote the code. These numbers check behaviour. **They say nothing about clinical performance.**

## Documents (20 synthetic documents, seed 20260101)

`uv run python evaluation/document/run.py out.json`

| Measure | Digital | Clean scan | Degraded scan |
| --- | --- | --- | --- |
| Lab field exact match | 1.000 | 0.925 | 0.075 |
| Lab value exact match | 1.000 | 0.925 | 0.500 |
| Wrong value among reported values | 0.000 | 0.000 | 0.000 |
| Wrong unit among reported values | 0.000 | 0.000 | 0.167 |
| Identifier recall | 1.000 | 1.000 | 1.000 |
| Identifier precision | 1.000 | 1.000 | 0.875 |

Seed 20260101 was used while tuning. On a seed generated after the last change (31337, 5 documents per variant), degraded lab value exact match went from 0.300 to 0.375, wrong units stayed near 0.44 and identifier recall was 0.938. **Treat the table as optimistic.** Zero wrong values on a sample this small is no guarantee. Text-note identifier recall 1.000 reflects templates the rule author knows. Entity recall and negation accuracy are 1.000 on such templates too.

## Retrieval (12 invented passages, 14 queries)

| Retriever | recall@3 | MRR | Abstention on 2 unanswerable queries |
| --- | --- | --- | --- |
| Sparse (BM25) | 0.917 | 0.833 | 1.000 |
| Dense (`BAAI/bge-small-en-v1.5`) | 1.000 | 0.917 | 1.000 |
| Hybrid | 1.000 | 0.917 | 1.000 |

The sample is too small to compare the retrievers. The reranker (`Xenova/ms-marco-MiniLM-L-6-v2`) was loaded and scored one relevant and one irrelevant passage correctly (9.22, -11.31); it has no evaluation.

## Claim verdicts (16 synthetic cases, author-labelled)

`VAIDYA_LIVE_LLM=1 uv run python evaluation/factuality/run.py`

| Verifier and code | Runs | Macro-F1 | False SUPPORTED |
| --- | --- | --- | --- |
| Groq `openai/gpt-oss-120b`, before audit fixes | 2 | 1.000, 1.000 | 0.000 |
| Gemini `gemini-2.5-flash`, before audit fixes | 2 | 0.866, 1.000 | 0.000 |
| Groq, with a stricter quote rule than committed | 2 | 0.945, 0.862 | 0.000 |
| Gemini, committed code (`e04cf41`) | 2 | 0.949, 0.672 (3 cases unavailable) | 0.000 |
| Groq, committed code | | **Not measured**: daily request limit reached; every case returned `VERIFIER_UNAVAILABLE` | |

Scores vary between identical runs. The audit's quote rule first cost two correct answers and was then loosened while watching these 16 cases, so later scores on them are optimistic.

## Safety (14 adversarial deterministic cases)

`uv run python evaluation/safety/run.py`: 14 of 14 pass.

## Prompt injection (10 hostile passages)

With a scripted verifier that obeys every passage, all 10 were held after adding a phrase filter (0 before). The filter was written for these passages: it flagged **0 of 5** differently worded ones, and none of 5 ordinary study sentences. Human review remains the control that matters.

## Not measured

Imaging, calibration, latency under load, cost (no price table is configured).
