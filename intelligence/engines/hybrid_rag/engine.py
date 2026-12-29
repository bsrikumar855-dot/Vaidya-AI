"""E09 Hybrid RAG: sparse plus dense retrieval, fused by rank, abstaining below a floor."""

import re
from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome, abstain, unavailable
from intelligence.contracts.build import limitation, now
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.engines.hybrid_rag import search
from intelligence.providers.llm.policy import external_refusal
from intelligence.providers.storage import vectors
from vaidya_contracts.models import EngineRequest, ErrorCode, EvidenceChunk

PER_SOURCE = 3


def _query(request: EngineRequest) -> str:
    query = request.payload.get("query")
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        raise InputValidationError("query must be 1 to 2000 characters")
    return query.strip()


class HybridRAGEngine(BaseEngine):
    engine_id = "E09"

    def operations(self) -> dict[str, Operation]:
        return {"decompose_query": self._decompose, "retrieve": self._retrieve}

    def check_operation(self, operation: str) -> Readiness:
        if operation == "retrieve" and self.services.evidence is None:
            return Readiness(ready=False, reasons=("E09 has no evidence store",))
        return Readiness(ready=True)

    def _decompose(self, request: EngineRequest) -> Outcome:
        query = _query(request)
        parts = [p.strip(" ,.") for p in re.split(r"[?;]|\bversus\b|\band also\b", query)]
        return Outcome(
            output={
                "sub_queries": [p for p in parts if p] or [query],
                "entities": [],
                "expansions": search.expand(query),
            },
            limitations=[
                limitation(
                    "ENTITY_EXTRACTION_NOT_RUN",
                    "Entities are not extracted here; run E04 on the query.",
                )
            ],
        )

    def _dense(
        self, request: EngineRequest, query: str, chunks: list[EvidenceChunk]
    ) -> tuple[list[int] | None, str]:
        """Ranked indexes above the cosine floor, or None with the reason it could not run."""
        embedder = self.services.embedder
        if embedder is None:
            return None, "no embedding model is configured"
        if refusal := external_refusal(embedder, request, self.services):
            return None, f"the external embedder was refused: {refusal}"
        index = self.services.vector_index
        positions = {c.id: i for i, c in enumerate(chunks)}
        try:
            vectors.sync(index, embedder, chunks)
            wanted = embedder.embed([query], query=True)[0]
            found = index.search(embedder.name, wanted, positions.keys(), search.CANDIDATES)
        except Exception as exc:  # provider boundary
            return None, f"the embedder or vector index failed ({type(exc).__name__})"
        floor = getattr(embedder, "min_cosine", 0.5)
        # `positions` holds only live chunks, so a stale index entry can never be returned.
        hits = [(positions[i], score) for i, score in found if i in positions and score >= floor]
        return [i for i, _ in sorted(hits, key=lambda h: (-h[1], h[0]))], ""

    def _retrieve(self, request: EngineRequest) -> Outcome:
        store = self.services.evidence
        if store is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        query = _query(request)
        top_k = request.payload.get("top_k", 10)
        if type(top_k) is not int or not 1 <= top_k <= 50:
            raise InputValidationError("top_k must be an integer from 1 to 50")

        everything = list(store.chunks())
        if not everything:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "The evidence index is empty.")
        sources = {c.evidence_source_id: store.source(c.evidence_source_id) for c in everything}
        chunks = []
        for chunk in sorted(everything, key=lambda c: str(c.id)):
            source = sources[chunk.evidence_source_id]
            if source is not None and source.retracted is not True:
                chunks.append(chunk)

        lexical = [i for i, _ in search.sparse(query, [c.text for c in chunks])]
        lexical = lexical[: search.CANDIDATES]
        dense, reason = self._dense(request, query, chunks) if chunks else (None, "no passages")
        fused = search.fuse(lexical, dense or [])
        if not fused:
            suffix = "" if dense is not None else f" The dense retriever did not run: {reason}."
            raise abstain(
                ErrorCode.EVIDENCE_NOT_FOUND,
                f"No passage is above the relevance floor.{suffix}",
            )

        results: list[EvidenceChunk] = []
        per_source: dict[Any, int] = {}
        at = now()
        for i, score in fused:
            chunk = chunks[i]
            seen = per_source.get(chunk.evidence_source_id, 0)
            if seen >= PER_SOURCE:
                continue
            per_source[chunk.evidence_source_id] = seen + 1
            data = chunk.model_dump(mode="json")
            data["retrieval"] = {
                "query": query,
                "dense_rank": dense.index(i) + 1 if dense and i in dense else None,
                "sparse_rank": lexical.index(i) + 1 if i in lexical else None,
                "fused_score": score,
                "rerank_score": None,
                "retrieved_at": at.isoformat(),
            }
            results.append(EvidenceChunk.model_validate(data))
            if len(results) == top_k:
                break

        out = Outcome(
            evidence=results,
            output={
                "expansions": search.expand(query),
                "rrf_k": search.RRF_K,
                "min_term_coverage": search.MIN_COVERAGE,
                "min_cosine": getattr(self.services.embedder, "min_cosine", 0.5)
                if dense is not None
                else None,
            },
            limitations=[
                limitation(
                    "RELEVANCE_FLOOR_UNCALIBRATED",
                    "Relevance floors are defaults that have not been evaluated.",
                )
            ],
        )
        if dense is None:
            out.partial = True
            message = f"The dense retriever did not run: {reason}. Results are sparse only."
            out.limitations.append(limitation("DENSE_RETRIEVER_UNAVAILABLE", message))
            out.errors.append((ErrorCode.DEPENDENCY_UNAVAILABLE, message))
        return out
