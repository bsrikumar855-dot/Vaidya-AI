"""E08 Knowledge Ingestion: licence gate, chunking, versioning and the dense index."""

from dataclasses import asdict
from typing import Any
from uuid import UUID

from intelligence.contracts.base import BaseEngine, Operation, Outcome, abstain, unavailable
from intelligence.contracts.build import dump, limitation
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.contracts.services import EvidenceStore
from intelligence.engines.knowledge_ingestion.sources import (
    MAX_CHARS,
    build_chunks,
    build_source,
    may_store_text,
    quality_tier,
)
from intelligence.providers.literature import ConnectorError
from intelligence.providers.literature.text import looks_like_instructions, sanitize
from intelligence.providers.storage import vectors
from intelligence.providers.storage.vectors import MemoryVectorIndex
from vaidya_contracts.models import EngineRequest, ErrorCode, EvidenceChunk

_TIER_NAMES = (
    "GUIDELINE",
    "SYSTEMATIC_REVIEW",
    "RCT",
    "OBSERVATIONAL",
    "CASE_REPORT",
    "REFERENCE",
    "UNGRADED",
)


class KnowledgeIngestionEngine(BaseEngine):
    engine_id = "E08"

    def operations(self) -> dict[str, Operation]:
        return {
            "ingest_source": self._ingest,
            "refresh_source": self._refresh,
            "rebuild_index": self._rebuild,
        }

    def check_operation(self, operation: str) -> Readiness:
        if self.services.evidence is None:
            return Readiness(ready=False, reasons=("E08 has no evidence store",))
        return Readiness(ready=True)

    def _store(self) -> EvidenceStore:
        if self.services.evidence is None:
            raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No evidence store is configured.")
        return self.services.evidence

    def _index(self, request: EngineRequest, chunks: list[EvidenceChunk], out: Outcome) -> None:
        """Persisted chunks stay unindexed, and say so, when no embedder can be used."""
        embedder = self.services.embedder
        why, code = "No embedding model is configured.", ErrorCode.MODEL_UNAVAILABLE
        if embedder is not None and embedder.external and not request.allow_external_providers:
            why = "The embedder is external and this request does not allow external providers."
        elif embedder is not None:
            try:
                vectors.sync(self.services.vector_index, embedder, chunks)
                return
            except Exception as exc:  # provider boundary
                why = f"Embedding or the vector index failed ({type(exc).__name__})."
                code = ErrorCode.DEPENDENCY_UNAVAILABLE
        out.partial = True
        out.limitations.append(limitation("NOT_INDEXED", f"{why} Chunks are stored, not indexed."))
        out.errors.append((code, why))

    def _unindex(self, chunks: list[EvidenceChunk], out: Outcome) -> None:
        """Retracted passages leave the index. Retrieval excludes them even if this fails."""
        try:
            self.services.vector_index.delete([c.id for c in chunks])
        except Exception as exc:  # provider boundary
            message = f"The vector index could not be purged ({type(exc).__name__})."
            out.partial = True
            out.limitations.append(limitation("INDEX_NOT_PURGED", message))
            out.errors.append((ErrorCode.DEPENDENCY_UNAVAILABLE, message))

    def _ingest(self, request: EngineRequest) -> Outcome:
        store = self._store()
        data, raw = request.payload.get("source"), request.payload.get("text", "")
        if not isinstance(data, dict) or not isinstance(raw, str):
            raise InputValidationError("payload needs a source object and an optional text string")
        if len(raw) > MAX_CHARS:
            raise InputValidationError("source text exceeds the size limit")
        types = data.get("publication_types") or []
        tier = data.get("quality_tier") or "UNGRADED"
        if not isinstance(types, list) or tier not in _TIER_NAMES:
            raise InputValidationError("invalid publication_types or quality_tier")
        text = sanitize(raw)
        permitted = may_store_text(str(data.get("source_system")), data.get("license"))
        source = build_source(
            request, self.engine_id, self.version, data, text if permitted else ""
        )
        if tier == "UNGRADED":
            tier = quality_tier([str(t) for t in types], source.source_system.value)
        out = Outcome()
        chunks: list[EvidenceChunk] = []
        if text and not permitted:
            out.partial = True
            message = "The licence is unknown or does not permit storing text; metadata only."
            out.limitations.append(limitation("METADATA_ONLY", message))
            out.errors.append((ErrorCode.FORBIDDEN, message))
        elif text:
            chunks = build_chunks(
                request, self.engine_id, self.version, source, text, tier, [str(t) for t in types]
            )
        earlier = store.source(source.id)
        others = self._versions(store, source)
        if source.retracted is True:
            self._retract(store, others, out)
        elif any(o.retracted is True for o in [*others, *([earlier] if earlier else [])]):
            source = source.model_copy(update={"retracted": True})
        store.add(source, chunks)
        if chunks and source.retracted is True:
            self._unindex(chunks, out)
        elif chunks:
            self._index(request, chunks, out)
        if looks_like_instructions(text):
            out.limitations.append(
                limitation("INSTRUCTION_LIKE_TEXT", "The source contains instruction-like text.")
            )
        if source.retracted is None:
            out.limitations.append(
                limitation("RETRACTION_UNKNOWN", "Retraction status is unknown.")
            )
        out.evidence = chunks
        out.output = {"source": dump(source), "chunk_ids": [str(c.id) for c in chunks]}
        return out

    def _retract(self, store: Any, sources: list[Any], out: Outcome) -> None:
        for source in sources:
            chunks = [c for c in store.chunks() if c.evidence_source_id == source.id]
            store.add(source.model_copy(update={"retracted": True}), chunks)
            self._unindex(chunks, out)

    @staticmethod
    def _versions(store: Any, source: Any) -> list[Any]:
        """Other stored versions of the same publication."""
        return [
            s
            for s in store.sources()
            if s.id != source.id
            and (s.source_system, s.external_id) == (source.source_system, source.external_id)
        ]

    def _refresh(self, request: EngineRequest) -> Outcome:
        store = self._store()
        try:
            source_id = UUID(str(request.payload.get("source_id")))
        except ValueError as exc:
            raise InputValidationError("payload needs a source_id") from exc
        old = store.source(source_id)
        if old is None:
            raise abstain(ErrorCode.NOT_FOUND, "The source is not in the store.")
        connector = self.services.literature.get(old.source_system.value)
        if connector is None:
            raise unavailable(
                ErrorCode.DEPENDENCY_UNAVAILABLE,
                f"No connector is configured for {old.source_system.value}.",
            )
        if not request.allow_external_providers:
            raise unavailable(ErrorCode.FORBIDDEN, "External sources are not allowed here.")
        try:
            found = connector.fetch(old.external_id)
        except ConnectorError as exc:
            raise unavailable(ErrorCode.PROVIDER_ERROR, str(exc)) from exc
        if found is None:
            raise abstain(ErrorCode.EVIDENCE_NOT_FOUND, "The source no longer resolves.")

        newly_retracted = found.retracted is True and old.retracted is not True
        old_chunks = [c for c in store.chunks() if c.evidence_source_id == old.id]
        out = Outcome()
        if newly_retracted:
            store.add(old.model_copy(update={"retracted": True}), old_chunks)
            self._unindex(old_chunks, out)
            self._retract(store, self._versions(store, old), out)
            self.services.emit("knowledge.retraction_detected", {"source_id": str(old.id)})

        text = sanitize(found.text or "")
        permitted = may_store_text(found.source_system, found.license)
        data: dict[str, Any] = asdict(found)
        if old.retracted is True or any(s.retracted is True for s in self._versions(store, old)):
            data["retracted"] = True
        new = build_source(request, self.engine_id, self.version, data, text if permitted else "")
        changed = (new.content_sha256, new.source_version) != (
            old.content_sha256,
            old.source_version,
        )
        if changed:
            chunks = []
            if permitted and text:
                types = list(found.publication_types)
                tier = quality_tier(types, found.source_system)
                chunks = build_chunks(request, self.engine_id, self.version, new, text, tier, types)
            store.add(new, chunks)
            if chunks and new.retracted is not True:
                self._index(request, chunks, out)
            out.evidence = chunks
        current = new if changed else store.source(old.id)
        out.output = {
            "source": dump(current or old),
            "changed": changed,
            "retraction_detected": newly_retracted,
        }
        return out

    def _rebuild(self, request: EngineRequest) -> Outcome:
        store, embedder = self._store(), self.services.embedder
        if embedder is None:
            raise unavailable(ErrorCode.MODEL_UNAVAILABLE, "No embedding model is configured.")
        if embedder.external and not request.allow_external_providers:
            raise unavailable(ErrorCode.FORBIDDEN, "The embedder is external and not allowed here.")
        index = self.services.vector_index
        everything = list(store.chunks())
        sources = {i: store.source(i) for i in {c.evidence_source_id for c in everything}}
        chunks = [
            c
            for c in everything
            if (source := sources[c.evidence_source_id]) is not None
            and source.retracted is not True
        ]
        try:
            index.clear(embedder.name)
            vectors.sync(index, embedder, chunks)
        except Exception as exc:  # provider boundary
            raise unavailable(
                ErrorCode.DEPENDENCY_UNAVAILABLE,
                f"The index was not rebuilt ({type(exc).__name__}).",
            ) from exc
        notes = []
        if isinstance(index, MemoryVectorIndex):
            notes.append(limitation("IN_MEMORY_INDEX", "The index is in memory; no Qdrant."))
        return Outcome(
            output={"chunk_count": len(chunks), "chunk_ids": sorted(str(c.id) for c in chunks)},
            limitations=notes,
        )
