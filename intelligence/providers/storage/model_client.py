"""HTTP client for model-service. It reports refusals as they are and never substitutes output."""

import hashlib
import math
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from vaidya_contracts.models import ErrorCode, ModelReference


class ModelServiceError(RuntimeError):
    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


@dataclass(frozen=True)
class ModelInference:
    model: ModelReference
    input_sha256: str
    scores: list[tuple[str, float]]
    duration_ms: int


class ModelServiceClient:
    def __init__(self, base_url: str = "", *, timeout_s: float = 90.0, client: Any = None) -> None:
        """`client` is any httpx.Client; one is created on first use otherwise."""
        self._base_url, self._timeout_s, self._client = base_url, timeout_s, client

    def infer(
        self, model_id: str, content: bytes, media_type: str, modality: str, correlation_id: UUID
    ) -> ModelInference:
        import httpx

        if self._client is None:
            self._client = httpx.Client(base_url=self._base_url, timeout=self._timeout_s)
        try:
            response = self._client.post(
                f"/v1/models/{model_id}/infer",
                content=content,
                headers={
                    "content-type": media_type,
                    "x-modality": modality,
                    "x-correlation-id": str(correlation_id),
                },
            )
        except httpx.TimeoutException as exc:
            raise ModelServiceError(ErrorCode.TIMEOUT, "The model service timed out.") from exc
        except httpx.HTTPError as exc:
            raise ModelServiceError(
                ErrorCode.DEPENDENCY_UNAVAILABLE, "The model service is unreachable."
            ) from exc
        if response.status_code != 200:
            raise _refusal(response)
        return _parse(response, model_id, hashlib.sha256(content).hexdigest())


def _refusal(response: Any) -> ModelServiceError:
    try:
        error = response.json()["error"]
        return ModelServiceError(ErrorCode(error["code"]), str(error["message"]))
    except (ValueError, KeyError, TypeError):
        return ModelServiceError(
            ErrorCode.DEPENDENCY_UNAVAILABLE,
            f"The model service failed with status {response.status_code}.",
        )


def _parse(response: Any, model_id: str, input_sha256: str) -> ModelInference:
    invalid = ModelServiceError(ErrorCode.MODEL_OUTPUT_INVALID, "Model output was discarded.")
    try:
        body = response.json()
        model = ModelReference.model_validate(body["model"])
        scores = [(str(s["label"]), float(s["score"])) for s in body["scores"]]
        duration_ms = int(body["duration_ms"])
        echoed = body["input_sha256"]
    except (ValueError, KeyError, TypeError) as exc:
        raise invalid from exc
    labels = [label for label, _ in scores]
    if (
        model.model_id != model_id
        or model.checksum_sha256 is None
        or echoed != input_sha256
        or not scores
        or len(set(labels)) != len(labels)
        or not all(label for label in labels)
        or not all(math.isfinite(v) and 0.0 <= v <= 1.0 for _, v in scores)
    ):
        raise invalid
    return ModelInference(model, input_sha256, scores, duration_ms)
