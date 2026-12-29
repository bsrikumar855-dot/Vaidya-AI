"""Local ONNX embedder and cross-encoder through fastembed. Weights download on first use."""

from collections.abc import Sequence
from typing import Any


class ModelLoadError(RuntimeError):
    """The model is not available; the caller must report it, never substitute another."""


def _load(kind: str, model: str, cache_dir: str | None) -> Any:
    try:
        if kind == "embedding":
            from fastembed import TextEmbedding

            return TextEmbedding(model_name=model, cache_dir=cache_dir)
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        return TextCrossEncoder(model_name=model, cache_dir=cache_dir)
    except Exception as exc:  # fastembed raises many types for a failed download
        raise ModelLoadError(f"{model} could not be loaded ({type(exc).__name__})") from exc


class FastEmbedEmbedder:
    external = False
    min_cosine = 0.6  # not calibrated on a validation split

    def __init__(self, model: str = "BAAI/bge-small-en-v1.5", cache_dir: str | None = None) -> None:
        self.name, self._cache_dir, self._model = model, cache_dir, None

    def embed(self, texts: Sequence[str], *, query: bool = False) -> list[list[float]]:
        if self._model is None:
            self._model = _load("embedding", self.name, self._cache_dir)
        run = self._model.query_embed if query else self._model.passage_embed
        return [[float(x) for x in v] for v in run(list(texts))]


class FastEmbedReranker:
    min_score = 0.0  # raw cross-encoder logit; not calibrated on a validation split

    def __init__(
        self, model: str = "Xenova/ms-marco-MiniLM-L-6-v2", cache_dir: str | None = None
    ) -> None:
        self.name, self._cache_dir, self._model = model, cache_dir, None

    def score(self, query: str, passages: Sequence[str]) -> list[float]:
        if self._model is None:
            self._model = _load("reranker", self.name, self._cache_dir)
        return [float(s) for s in self._model.rerank(query, list(passages))]
