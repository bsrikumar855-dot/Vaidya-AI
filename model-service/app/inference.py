"""Verified, lazy checkpoint loading and inference.

Only ONNX is loaded: it carries no executable pickle (SEC-11). Upstream PyTorch files must be
converted offline, and the manifest checksum is that of the converted file.
"""

import hashlib
import math
import threading
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vaidya_contracts.models import ErrorCode, ModelManifest, ModelManifestAvailability

from .errors import ModelError
from .preprocessing import chest_xray_tensor


@dataclass(frozen=True)
class RunnerSpec:
    """What the exported graph must produce: one score in [0, 1] per label, in this order."""

    labels: tuple[str, ...]
    resolution: int


RUNNERS: dict[str, RunnerSpec] = {
    # Label order from upstream torchxrayvision/models.py, read 2026-12-29. The export must
    # output plain sigmoid scores, without upstream's operating-point rescaling (op_norm).
    "torchxrayvision-densenet121-res224-all": RunnerSpec(
        labels=(
            "Atelectasis",
            "Consolidation",
            "Infiltration",
            "Pneumothorax",
            "Edema",
            "Emphysema",
            "Fibrosis",
            "Effusion",
            "Pneumonia",
            "Pleural_Thickening",
            "Cardiomegaly",
            "Nodule",
            "Mass",
            "Hernia",
            "Lung Lesion",
            "Fracture",
            "Lung Opacity",
            "Enlarged Cardiomediastinum",
        ),
        resolution=224,
    )
}

MAX_CHECKPOINT_BYTES = 2 * 1024**3


def onnx_session(checkpoint: bytes) -> Any:
    try:
        import onnxruntime  # type: ignore[import-untyped]
    except ImportError as exc:
        raise ModelError(
            ErrorCode.MODEL_UNAVAILABLE, "The inference runtime is not installed."
        ) from exc
    try:
        return onnxruntime.InferenceSession(checkpoint, providers=["CPUExecutionProvider"])
    except Exception as exc:  # onnxruntime raises its own unexported types
        raise ModelError(
            ErrorCode.MODEL_UNAVAILABLE, "The checkpoint could not be loaded."
        ) from exc


class ModelRunner:
    def __init__(
        self,
        weights_dir: Path | None,
        *,
        runners: Mapping[str, RunnerSpec] = RUNNERS,
        session_factory: Callable[[bytes], Any] = onnx_session,
        max_checkpoint_bytes: int = MAX_CHECKPOINT_BYTES,
    ) -> None:
        self._dir = weights_dir
        self._runners = runners
        self._factory = session_factory
        self._max_bytes = max_checkpoint_bytes
        self._sessions: dict[str, Any] = {}
        self._lock = threading.Lock()

    def load(self, manifest: ModelManifest) -> Any:
        """Return a session only for an AVAILABLE manifest whose file matches its SHA-256."""
        unavailable = ModelError(
            ErrorCode.MODEL_UNAVAILABLE, "No validated checkpoint is installed."
        )
        model_id = manifest.model_id
        if manifest.availability is not ModelManifestAvailability.AVAILABLE:
            raise unavailable
        if model_id not in self._runners or self._dir is None or not manifest.checksum_sha256:
            raise unavailable
        with self._lock:
            if model_id not in self._sessions:
                path = self._dir / f"{model_id}.onnx"
                if not path.is_file() or path.stat().st_size > self._max_bytes:
                    raise unavailable
                # Hash and load the same bytes, so the file cannot be swapped in between.
                data = path.read_bytes()
                if hashlib.sha256(data).hexdigest() != manifest.checksum_sha256.root:
                    raise ModelError(
                        ErrorCode.MODEL_CHECKSUM_MISMATCH,
                        "The checkpoint does not match its manifest and was not loaded.",
                    )
                self._sessions[model_id] = self._factory(data)
            return self._sessions[model_id]

    def infer(
        self, manifest: ModelManifest, content: bytes, timeout_s: float
    ) -> list[tuple[str, float]]:
        session = self.load(manifest)
        spec = self._runners[manifest.model_id]
        tensor = chest_xray_tensor(content, spec.resolution)
        options, timer = None, None
        if self._factory is onnx_session:
            import onnxruntime

            options = onnxruntime.RunOptions()
            timer = threading.Timer(timeout_s, lambda: setattr(options, "terminate", True))
            timer.start()
        try:
            outputs = session.run(None, {session.get_inputs()[0].name: tensor}, options)
        except Exception as exc:  # onnxruntime raises its own unexported types
            raise ModelError(ErrorCode.INTERNAL_ERROR, "Inference failed.") from exc
        finally:
            if timer:
                timer.cancel()
        invalid = ModelError(ErrorCode.MODEL_OUTPUT_INVALID, "Model output was discarded.")
        if len(outputs) < 1 or getattr(outputs[0], "shape", None) != (1, len(spec.labels)):
            raise invalid
        scores = [float(v) for v in outputs[0][0]]
        if not all(math.isfinite(v) and 0.0 <= v <= 1.0 for v in scores):
            raise invalid
        return list(zip(spec.labels, scores, strict=True))
