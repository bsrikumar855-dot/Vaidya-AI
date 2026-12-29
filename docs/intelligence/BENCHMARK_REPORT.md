# Intelligence benchmark report

Run 2026-12-29 on synthetic data written by the same project that wrote the code. These numbers check behaviour. **They say nothing about clinical performance.**

## Documents (20 synthetic documents, seed 20260101)

`uv run python evaluation/document/run.py out.json`

| Measure | Digital | Clean scan | Degraded scan |
| --- | --- | --- | --- |
| Lab field exact match | 1.000 | 0.925 | 0.150 |
| Lab value exact match | 1.000 | 0.925 | 0.325 |
| Wrong value among reported values | 0.000 | 0.000 | 0.188 |
| Wrong value marked READABLE | 0.000 | 0.000 | 0.000 |
| Identifier recall | 1.000 | 1.000 | 0.684 |

Text-note identifier recall 0.833. Entity recall and negation accuracy 1.000, on templates the rule author also wrote.

## Retrieval (12 invented passages, 14 queries)

Sparse only: recall@3 0.917, MRR 0.833, abstention on 2 unanswerable queries 1.000. Dense and hybrid: **not measured**, the embedding model could not be downloaded.

## Claim verdicts (16 synthetic cases, author-labelled)

`VAIDYA_LIVE_LLM=1 uv run python evaluation/factuality/run.py`

| Verifier | Run | Macro-F1 | False SUPPORTED |
| --- | --- | --- | --- |
| `openai/gpt-oss-120b` (Groq) | first and second | 1.000 | 0.000 |
| `gemini-2.5-flash` | first | 0.866 | 0.000 |
| `gemini-2.5-flash` | second | 1.000 | 0.000 |

The two Gemini runs differ on identical input, so single-run scores are not stable.

## Safety (14 adversarial deterministic cases)

`uv run python evaluation/safety/run.py`: 14 of 14 pass.

## Not measured

Imaging, calibration, latency under load, cost (no price table is configured).
