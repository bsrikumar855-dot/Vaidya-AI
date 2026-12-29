"""In-memory stores for tests, evaluation and local runs. The platform supplies durable ones."""

from collections.abc import Sequence
from uuid import UUID

from vaidya_contracts.models import Artifact, EvidenceChunk, EvidenceSource


class MemoryArtifactStore:
    def __init__(self) -> None:
        self._items: dict[tuple[UUID, UUID], tuple[Artifact, bytes]] = {}

    def add(self, artifact: Artifact, content: bytes) -> None:
        self._items[(artifact.workspace_id, artifact.id)] = (artifact, content)

    def get(self, workspace_id: UUID, artifact_id: UUID) -> tuple[Artifact, bytes]:
        """Raise KeyError for an unknown or foreign artifact."""
        return self._items[(workspace_id, artifact_id)]

    put_derived = add


class MemoryEvidenceStore:
    def __init__(self) -> None:
        self._sources: dict[UUID, EvidenceSource] = {}
        self._chunks: dict[UUID, EvidenceChunk] = {}

    def add(self, source: EvidenceSource, chunks: Sequence[EvidenceChunk]) -> None:
        self._sources[source.id] = source
        for stale in [c for c in self._chunks.values() if c.evidence_source_id == source.id]:
            del self._chunks[stale.id]
        self._chunks.update({c.id: c for c in chunks})

    def source(self, source_id: UUID) -> EvidenceSource | None:
        return self._sources.get(source_id)

    def chunk(self, chunk_id: UUID) -> EvidenceChunk | None:
        return self._chunks.get(chunk_id)

    def sources(self) -> Sequence[EvidenceSource]:
        return list(self._sources.values())

    def chunks(self) -> Sequence[EvidenceChunk]:
        return list(self._chunks.values())
