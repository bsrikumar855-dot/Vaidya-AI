# Hybrid RAG

Design for E09 and E10 (FR-0701, FR-0702). Status: NOT_STARTED. Flow: [WF-08](../architecture/WORKFLOWS.md#wf-08-hybrid-rag).

| Stage | Design | Recorded in the trace |
| --- | --- | --- |
| Decomposition | Split into single-aspect sub-queries, population/intervention/outcome where it applies | Sub-queries |
| Entity extraction | E04 on the query | Entities |
| Expansion | Vocabulary synonyms and abbreviations; no free LLM invention of terms | Added terms and origin |
| Dense search | Embedding index in Qdrant, one collection per embedding version | `dense_rank` |
| Sparse search | Lexical index; exact drug names, codes and doses matter | `sparse_rank` |
| Fusion | Reciprocal rank fusion | `fused_score` |
| Reranking | Cross-encoder on the top candidates | `rerank_score` |
| Quality rules | Exclude retracted, prefer stronger study types on ties, limit chunks per source | Reason for exclusion |
| Decision | Below the evaluated relevance threshold: abstain | Threshold and version |

Fusion: `score(d) = Σ 1 / (k + rank_i(d))`. Start with `k = 60`, 50 candidates per list and 20 reranked; these are defaults to tune, not findings.

## Open choices

- **Embedding model**: compare one general and one biomedical model on the retrieval set. Check weight licence and maximum input length. Embeddings are models and need manifests.
- **Sparse index**: Qdrant sparse vectors or PostgreSQL full-text search. Decide by recall and by operational cost.
- **Reranker**: cross-encoder that runs on CPU within the latency budget.

Record results in an ADR.

## Rules

- Search for opposing evidence as well as supporting evidence.
- Fused and rerank scores order passages. They are not probabilities and are never shown as confidence.
- Answers may use only returned chunks; each statement cites chunk ids and exact quotes, checked by E12.
- External embedding providers receive only permitted data classes; case text stays local unless policy allows otherwise.
- "Nothing found", "source unavailable" and "index empty" are three different messages.

Evaluation: recall@k, nDCG@10, MRR, citation validity and correct-abstention rate, reported for each stage alone and together. See [RAG_EVALUATION.md](../evaluation/RAG_EVALUATION.md).
