# Retrieval models installed: bge-small-en-v1.5 and ms-marco-MiniLM-L-6-v2

Local ONNX models loaded through fastembed. The embedder serves E09 dense retrieval when one is configured. No component configures the reranker, so **E10 reranking is disabled by default** and returns `UNAVAILABLE`.

## Files, checksums and licences

| | Embedder | Reranker |
| --- | --- | --- |
| Name in code | `BAAI/bge-small-en-v1.5` | `Xenova/ms-marco-MiniLM-L-6-v2` |
| Repository downloaded | `Qdrant/bge-small-en-v1.5-onnx-Q` (quantized) | `Xenova/ms-marco-MiniLM-L-6-v2` |
| Revision | `aa8f8b060edb00e03bfdd08813a2949946c8ba55` | `a09144355adeed5f58c8ed011d209bf8ee5a1fec` |
| ONNX SHA-256 | `51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431` | `c623d0bcb99f4622beb413eaef00cfbe5db20df9f1dd982da4b4f26022881870` |
| Licence on that repository's card | `mit` | **none stated** |
| Licence on the original model's card | `mit` (BAAI: released models free for commercial use) | `apache-2.0` (`cross-encoder/ms-marco-MiniLM-L6-v2`) |
| Training data | not reviewed | MS MARCO, per the original card; its terms were not reviewed |

Cards were read on 2026-12-31. Neither licence is fully verified for a manifest: training data terms are unreviewed, and the reranker repository states no licence of its own.

## Our measurement

162 invented passages, 162 answerable and 40 unanswerable queries, bootstrap 95% intervals. Method: [benchmark.py](../../evaluation/retrieval/benchmark.py). Reproduce with `python evaluation/retrieval/benchmark.py OUT.json`; result files are not committed.

| System | recall@1 | recall@5 | recall@10 | nDCG@10 | Abstains on unanswerable |
| --- | --- | --- | --- | --- | --- |
| BM25 with the E09 coverage floor | 0.321 | 0.327 | 0.327 | 0.324 | 0.900 |
| Embedder alone | 0.691 | 0.864 | 0.957 | 0.810 | 0.350 |
| E09 fusion | 0.667 | 0.846 | 0.951 | 0.792 | 0.350 |
| Reranker order only, no cutoff | 0.698 | 0.981 | 0.988 | 0.855 | 0.350 |
| E10 as shipped (cutoff 0.0) | 0.599 | 0.685 | 0.691 | 0.654 | 0.875 |

- E10 as shipped is worse than fusion: nDCG@10 difference -0.138 (-0.213 to -0.066). It stays disabled.
- The reranker's ordering is not the cause; the uncalibrated cutoff removes relevant passages. A cutoff needs calibrating on separate data before E10 is enabled.
- Fusion did not beat the embedder alone here.
- BM25 is low largely because a passage sharing only one of three query words falls under the 0.34 coverage floor. The floor was not tuned on this set.

## Selection status

These are the models already in use. **No alternative was installed or compared**, including [MedCPT](medcpt.md), so this is a baseline and not a selection between candidates.
