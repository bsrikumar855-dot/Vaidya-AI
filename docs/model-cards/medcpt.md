# MedCPT retrieval family

Status: candidates, `UNAVAILABLE`. Query encoder (E09), article encoder (E08) and cross-encoder (E10) for FR-0701.

These are proposed because they target biomedical search. Licence, checkpoint revision, embedding dimension and input limits are **not verified**: the model host was not reachable from the environment in which this card was written.

**Selection benchmark:** compare with a general-purpose embedding and reranker on the retrieval evaluation set (recall@20, nDCG@10). Keep MedCPT only if it wins. Include guideline and drug-label passages, which differ from article abstracts.

**Constraints:** the Qdrant collection name must include the encoder version, and changing the encoder requires a full re-index. Relevance scores are never shown as clinical confidence.
