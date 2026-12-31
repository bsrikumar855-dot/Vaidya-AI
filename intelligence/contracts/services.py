"""Ports the platform (or a test) supplies to engines. Engines never open databases or storage."""

from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol
from uuid import UUID

from vaidya_contracts.models import Artifact, EvidenceChunk, EvidenceSource


class ArtifactStore(Protocol):
    """Implementations must enforce workspace and case authorization before returning bytes."""

    def get(self, workspace_id: UUID, artifact_id: UUID) -> tuple[Artifact, bytes]: ...

    def put_derived(self, artifact: Artifact, content: bytes) -> None: ...


class EvidenceStore(Protocol):
    """Authoritative store of literature sources and chunks (PostgreSQL in the platform)."""

    def add(self, source: EvidenceSource, chunks: Sequence[EvidenceChunk]) -> None: ...

    def source(self, source_id: UUID) -> EvidenceSource | None: ...

    def chunk(self, chunk_id: UUID) -> EvidenceChunk | None: ...

    def chunks(self) -> Sequence[EvidenceChunk]: ...

    def sources(self) -> Sequence[EvidenceSource]:
        """Every stored source, including those without stored text."""
        ...


class VectorIndex(Protocol):
    """Derived data keyed by embedding model, rebuildable from the EvidenceStore.

    search() may only return ids in `allowed`; engines pass the live, unretracted chunk ids.
    """

    def missing(self, model: str, hashes: Mapping[UUID, str]) -> set[UUID]:
        """Ids not indexed for this model, or indexed with another text hash."""
        ...

    def upsert(self, model: str, points: Sequence[tuple[UUID, str, list[float]]]) -> None: ...

    def search(
        self, model: str, vector: Sequence[float], allowed: Collection[UUID], limit: int
    ) -> list[tuple[UUID, float]]:
        """(chunk id, cosine similarity), best first."""
        ...

    def delete(self, chunk_ids: Collection[UUID]) -> None:
        """Remove the chunks from every model's index."""
        ...

    def clear(self, model: str) -> None: ...


class CheckpointStore(Protocol):
    """Durable JSON-serialisable run state (PostgreSQL in the platform), keyed by workspace.

    Holds clinical content. load() returns None for an unknown or foreign run. The platform
    must let only one worker run a given run id at a time.
    """

    def save(self, workspace_id: UUID, run_id: UUID, checkpoint: dict[str, Any]) -> None: ...

    def load(self, workspace_id: UUID, run_id: UUID) -> dict[str, Any] | None: ...


def _memory_index() -> VectorIndex:
    from intelligence.providers.storage.vectors import MemoryVectorIndex

    return MemoryVectorIndex()


class Embedder(Protocol):
    name: str
    external: bool

    def embed(self, texts: Sequence[str], *, query: bool = False) -> list[list[float]]: ...


class Reranker(Protocol):
    name: str

    def score(self, query: str, passages: Sequence[str]) -> list[float]: ...


@dataclass(frozen=True)
class LLMResponse:
    data: dict[str, Any]
    provider: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0


class LLMProvider(Protocol):
    name: str
    model: str
    external: bool

    def complete_json(
        self, system: str, user: str, schema: dict[str, Any], *, timeout_s: float
    ) -> LLMResponse: ...


@dataclass
class Services:
    """Everything optional. A missing service makes dependent operations explicitly unavailable."""

    artifacts: ArtifactStore | None = None
    evidence: EvidenceStore | None = None
    embedder: Embedder | None = None
    vector_index: VectorIndex = field(default_factory=_memory_index)
    checkpoints: CheckpointStore | None = None
    checkpoint_key: bytes | None = field(default=None, repr=False)  # required with checkpoints
    reranker: Reranker | None = None
    generator: LLMProvider | None = None
    verifier: LLMProvider | None = None
    literature: dict[str, Any] = field(default_factory=dict)
    model_client: Any = None
    emit: Callable[[str, dict[str, Any]], None] = lambda event, data: None
    cancelled: Callable[[], bool] = lambda: False
