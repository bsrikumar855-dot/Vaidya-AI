"""Gemini embeddings REST (batchEmbedContents). External: only public or permitted text goes here."""

import os
from collections.abc import Sequence
from typing import Any

from intelligence.providers.embeddings.fastembed_local import ModelLoadError

_URL = "https://generativelanguage.googleapis.com/v1beta/models/"


class GeminiEmbedder:
    external = True
    min_cosine = 0.6  # not calibrated on a validation split

    def __init__(
        self,
        model: str = "gemini-embedding-001",
        *,
        dimensions: int = 768,
        api_key: str | None = None,
        transport: Any = None,
        timeout_s: float = 30.0,
    ) -> None:
        self.name, self._dimensions = model, dimensions
        # A placeholder is enough where an egress proxy injects the real key.
        self._key = api_key or os.environ.get("GEMINI_API_KEY") or "proxy-injected"
        self._transport, self._timeout = transport, timeout_s

    def embed(self, texts: Sequence[str], *, query: bool = False) -> list[list[float]]:
        import httpx

        task = "RETRIEVAL_QUERY" if query else "RETRIEVAL_DOCUMENT"
        vectors: list[list[float]] = []
        with httpx.Client(transport=self._transport, timeout=self._timeout) as client:
            for start in range(0, len(texts), 100):
                batch = texts[start : start + 100]
                requests = [
                    {
                        "model": f"models/{self.name}",
                        "content": {"parts": [{"text": text}]},
                        "taskType": task,
                        "outputDimensionality": self._dimensions,
                    }
                    for text in batch
                ]
                try:
                    response = client.post(
                        f"{_URL}{self.name}:batchEmbedContents",
                        headers={"x-goog-api-key": self._key, "User-Agent": "vaidya-ai-research"},
                        json={"requests": requests},
                    )
                    response.raise_for_status()
                    found = [list(map(float, e["values"])) for e in response.json()["embeddings"]]
                except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                    status = getattr(getattr(exc, "response", None), "status_code", "")
                    raise ModelLoadError(
                        f"{self.name} request failed ({type(exc).__name__} {status})".strip()
                    ) from exc
                if len(found) != len(batch) or any(len(v) != self._dimensions for v in found):
                    raise ModelLoadError(f"{self.name} returned an unexpected shape")
                vectors += found
        return vectors
