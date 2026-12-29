"""Decode an image and prepare a chest X-ray tensor. Parity with upstream is not yet verified."""

from io import BytesIO
from typing import Any

from vaidya_contracts.models import ErrorCode

from .errors import ModelError

MAX_PIXELS = 50_000_000
_FULL_SCALE = {"L": 255.0, "RGB": 255.0, "RGBA": 255.0, "I;16": 65535.0, "I": 65535.0}


def chest_xray_tensor(content: bytes, resolution: int) -> Any:
    """Return float32 [1, 1, resolution, resolution] scaled to [-1024, 1024] by bit depth."""
    try:
        import numpy as np
        from PIL import Image
    except ImportError as exc:
        raise ModelError(
            ErrorCode.MODEL_UNAVAILABLE, "The inference runtime is not installed."
        ) from exc

    invalid = ModelError(ErrorCode.VALIDATION_FAILED, "The image could not be decoded.")
    try:
        image = Image.open(BytesIO(content), formats=("PNG", "JPEG"))
        if image.width * image.height > MAX_PIXELS:
            raise ModelError(ErrorCode.PAYLOAD_TOO_LARGE, "The image has too many pixels.")
        image.load()
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as exc:
        if isinstance(exc, ModelError):
            raise
        raise invalid from exc
    scale = _FULL_SCALE.get(image.mode)
    if scale is None:
        raise ModelError(ErrorCode.VALIDATION_FAILED, "Unsupported image pixel mode.")
    pixels: Any = np.asarray(image, dtype=np.float32)
    if pixels.ndim == 3:
        pixels = pixels[:, :, :3].mean(axis=2)
    side = min(pixels.shape)
    top, left = (pixels.shape[0] - side) // 2, (pixels.shape[1] - side) // 2
    pixels = pixels[top : top + side, left : left + side]
    pixels = (2.0 * pixels / scale - 1.0) * 1024.0
    resized = Image.fromarray(pixels.astype(np.float32)).resize(
        (resolution, resolution), Image.Resampling.BILINEAR
    )
    return np.asarray(resized, dtype=np.float32)[None, None, :, :]
