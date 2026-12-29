"""In-memory vector index, and the one way chunks get into any index. The store is authoritative."""

import math
from collections.abc import Collection, Mapping, Sequence
from uuid import UUID

from intelligence.contracts.services import Embedder, VectorIndex
from vaidya_contracts.models import EvidenceChunk


def sync(index: VectorIndex, embedder: Embedder, chunks: Sequence[EvidenceChunk]) -> None:
    """Embed and add only what the index does not hold for this model."""
    wanted = {c.id: c for c in chunks}
    missing = index.missing(embedder.name, {i: c.text_sha256 for i, c in wanted.items()})
    todo = [c for i, c in wanted.items() if i in missing]
    if todo:
        found = embedder.embed([c.text for c in todo])
        index.upsert(
            embedder.name,
            [(c.id, c.text_sha256, v) for c, v in zip(todo, found, strict=True)],
        )


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0


class MemoryVectorIndex:
    """Process-local default. A new process rebuilds it from the evidence store on first use."""

    def __init__(self) -> None:
        self._models: dict[str, dict[UUID, tuple[str, list[float]]]] = {}

    def missing(self, model: str, hashes: Mapping[UUID, str]) -> set[UUID]:
        held = self._models.get(model, {})
        return {i for i, digest in hashes.items() if i not in held or held[i][0] != digest}

    def upsert(self, model: str, points: Sequence[tuple[UUID, str, list[float]]]) -> None:
        held = self._models.setdefault(model, {})
        held.update({i: (digest, vector) for i, digest, vector in points})

    def search(
        self, model: str, vector: Sequence[float], allowed: Collection[UUID], limit: int
    ) -> list[tuple[UUID, float]]:
        held = self._models.get(model, {})
        scored = [(i, cosine(vector, held[i][1])) for i in allowed if i in held]
        return sorted(scored, key=lambda s: (-s[1], str(s[0])))[:limit]

    def delete(self, chunk_ids: Collection[UUID]) -> None:
        for held in self._models.values():
            for chunk_id in chunk_ids:
                held.pop(chunk_id, None)

    def clear(self, model: str) -> None:
        self._models.pop(model, None)
