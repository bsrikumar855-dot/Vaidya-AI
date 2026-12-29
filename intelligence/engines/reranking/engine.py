"""E10 Evidence Reranking: cross-encoder ordering and deterministic quality grading."""

import json
from uuid import UUID

from intelligence.contracts.base import BaseEngine, Operation, Outcome, abstain, unavailable
from intelligence.contracts.build import limitation, now
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.engines.knowledge_ingestion.sources import quality_tier
from vaidya_contracts.models import (
    EngineRequest,
    ErrorCode,
    EvidenceChunk,
    EvidenceSource,
    ModelReference,
)


class RerankingEngine(BaseEngine):
    engine_id = "E10"

    def operations(self) -> dict[str, Operation]:
        return {"rerank": self._rerank, "grade_quality": self._grade}

    def check_operation(self, operation: str) -> Readiness:
        if self.services.evidence is None:
            return Readiness(ready=False, reasons=("E10 has no evidence store",))
        return Readiness(ready=True)

    def _load(
        self, request: EngineRequest
    ) -> tuple[list[tuple[EvidenceChunk, EvidenceSource]], int]:
        store = self.services.evidence
        if store is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        ids = request.payload.get("chunk_ids")
        if not isinstance(ids, list) or not ids or len(ids) > 200:
            raise InputValidationError("chunk_ids must list 1 to 200 ids")
        found, retracted = [], 0
        for raw in dict.fromkeys(str(i) for i in ids):
            try:
                chunk = store.chunk(UUID(raw))
            except ValueError as exc:
                raise InputValidationError("chunk_ids must be UUIDs") from exc
            source = store.source(chunk.evidence_source_id) if chunk else None
            if chunk is None or source is None:
                raise InputValidationError("unknown chunk id")
            if source.retracted is True:
                retracted += 1
            else:
                found.append((chunk, source))
        return found, retracted

    def _rerank(self, request: EngineRequest) -> Outcome:
        query = request.payload.get("query")
        if not isinstance(query, str) or not query.strip():
            raise InputValidationError("payload needs a query")
        items, retracted = self._load(request)
        reranker = self.services.reranker
        if reranker is None:
            raise unavailable(
                ErrorCode.MODEL_UNAVAILABLE, "No reranker is configured: results are NOT_RERANKED."
            )
        if not items:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "Every candidate source is retracted.")
        try:
            scores = reranker.score(query, [c.text for c, _ in items])
        except Exception as exc:  # provider boundary
            raise unavailable(
                ErrorCode.MODEL_UNAVAILABLE,
                f"The reranker failed ({type(exc).__name__}): results are NOT_RERANKED.",
            ) from exc
        if len(scores) != len(items):
            raise unavailable(ErrorCode.MODEL_OUTPUT_INVALID, "The reranker returned a bad shape.")
        cutoff = getattr(reranker, "min_score", None)
        at = now().isoformat()
        results = []
        for score, (chunk, _) in sorted(
            zip(scores, items, strict=True), key=lambda p: (-p[0], str(p[1][0].id))
        ):
            if cutoff is not None and score < cutoff:
                continue
            data = chunk.model_dump(mode="json")
            data["retrieval"] = (
                data["retrieval"]
                or {"query": query, "dense_rank": None, "sparse_rank": None, "fused_score": None}
            ) | {"rerank_score": float(score), "retrieved_at": at}
            results.append(EvidenceChunk.model_validate(data))
        if not results:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "All candidates are below the cutoff.")
        note = (
            "No relevance cutoff is set for this reranker."
            if cutoff is None
            else "The relevance cutoff has not been evaluated."
        )
        limitations = [limitation("RELEVANCE_CUTOFF_UNCALIBRATED", note)]
        if retracted:
            limitations.append(
                limitation("RETRACTED_SOURCE", f"{retracted} retracted passage(s) were excluded.")
            )
        return Outcome(
            evidence=results,
            limitations=limitations,
            model=ModelReference(
                model_id=reranker.name,
                version="unpinned",
                checksum_sha256=None,
                provider="reranker",
            ),
        )

    def _grade(self, request: EngineRequest) -> Outcome:
        items, retracted = self._load(request)
        results = []
        for chunk, source in items:
            try:
                types = json.loads(chunk.provenance.notes or "{}").get("publication_types", [])
            except (ValueError, AttributeError):
                types = []
            data = chunk.model_dump(mode="json")
            if data["quality_tier"] == "UNGRADED":
                data["quality_tier"] = quality_tier(types, source.source_system.value)
            results.append(EvidenceChunk.model_validate(data))
        limitations = []
        if retracted:
            limitations.append(
                limitation("RETRACTED_SOURCE", f"{retracted} retracted passage(s) were excluded.")
            )
        return Outcome(
            evidence=results,
            output={"tiers": {str(c.id): c.quality_tier.value for c in results}},
            limitations=limitations,
        )
