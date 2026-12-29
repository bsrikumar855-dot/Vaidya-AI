"""Ports the platform (or a test) supplies to engines. Engines never open databases or storage."""

from collections.abc import Callable, Sequence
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
    reranker: Reranker | None = None
    generator: LLMProvider | None = None
    verifier: LLMProvider | None = None
    literature: dict[str, Any] = field(default_factory=dict)
    model_client: Any = None
    emit: Callable[[str, dict[str, Any]], None] = lambda event, data: None
    cancelled: Callable[[], bool] = lambda: False
