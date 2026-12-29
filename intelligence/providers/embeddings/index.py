"""In-memory vector index keyed by embedder and passage hash. Rebuildable from the evidence store."""

import math
from collections.abc import Sequence
from weakref import WeakKeyDictionary

from intelligence.contracts.services import Embedder
from vaidya_contracts.models import EvidenceChunk

# ponytail: process-local dict; Qdrant replaces it when the platform supplies a vector store.
_INDEX: "WeakKeyDictionary[Embedder, dict[str, list[float]]]" = WeakKeyDictionary()


def index(embedder: Embedder, chunks: Sequence[EvidenceChunk]) -> list[list[float]]:
    """Vectors for the chunks, embedding only the ones not yet indexed."""
    cache = _INDEX.setdefault(embedder, {})
    missing = {c.text_sha256: c.text for c in chunks if c.text_sha256 not in cache}
    if missing:
        vectors = embedder.embed(list(missing.values()))
        cache.update(zip(missing, vectors, strict=True))
    return [cache[c.text_sha256] for c in chunks]


def clear(embedder: Embedder) -> None:
    _INDEX.pop(embedder, None)


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    norm = math.hypot(*a) * math.hypot(*b)
    return sum(x * y for x, y in zip(a, b, strict=True)) / norm if norm else 0.0
