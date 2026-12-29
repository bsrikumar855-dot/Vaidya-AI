"""Qdrant adapter for the VectorIndex port (ADR-0007): one collection per embedding model.

Holds chunk ids, text hashes and vectors only; it can be dropped and rebuilt at any time.
"""

import hashlib
from collections.abc import Collection, Mapping, Sequence
from typing import Any
from uuid import UUID

BATCH = 256


class QdrantVectorIndex:
    def __init__(self, client: Any, prefix: str = "vaidya_evidence") -> None:
        """`client` is a qdrant_client.QdrantClient; the platform configures it."""
        self._client, self._prefix = client, f"{prefix}__"

    def _collection(self, model: str) -> str:
        return self._prefix + hashlib.sha256(model.encode()).hexdigest()[:16]

    def missing(self, model: str, hashes: Mapping[UUID, str]) -> set[UUID]:
        name, ids = self._collection(model), list(hashes)
        if not self._client.collection_exists(name):
            return set(ids)
        held: dict[UUID, Any] = {}
        for start in range(0, len(ids), BATCH):
            found = self._client.retrieve(
                name, [str(i) for i in ids[start : start + BATCH]], with_payload=True
            )
            held.update({UUID(str(p.id)): (p.payload or {}).get("text_sha256") for p in found})
        return {i for i in ids if held.get(i) != hashes[i]}

    def upsert(self, model: str, points: Sequence[tuple[UUID, str, list[float]]]) -> None:
        from qdrant_client import models

        if not points:
            return
        name = self._collection(model)
        if not self._client.collection_exists(name):
            size = len(points[0][2])
            self._client.create_collection(
                name,
                vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE),
            )
        for start in range(0, len(points), BATCH):
            self._client.upsert(
                name,
                [
                    models.PointStruct(id=str(i), vector=v, payload={"text_sha256": digest})
                    for i, digest, v in points[start : start + BATCH]
                ],
            )

    def search(
        self, model: str, vector: Sequence[float], allowed: Collection[UUID], limit: int
    ) -> list[tuple[UUID, float]]:
        from qdrant_client import models

        name = self._collection(model)
        if not allowed or not self._client.collection_exists(name):
            return []
        # ponytail: sends every live id as the filter; use payload filters when the corpus is large.
        only = models.Filter(must=[models.HasIdCondition(has_id=[str(i) for i in allowed])])
        found = self._client.query_points(name, query=list(vector), query_filter=only, limit=limit)
        return [(UUID(str(p.id)), float(p.score)) for p in found.points]

    def delete(self, chunk_ids: Collection[UUID]) -> None:
        if not chunk_ids:
            return
        for collection in self._client.get_collections().collections:
            if collection.name.startswith(self._prefix):
                self._client.delete(collection.name, [str(i) for i in chunk_ids])

    def clear(self, model: str) -> None:
        name = self._collection(model)
        if self._client.collection_exists(name):
            self._client.delete_collection(name)
