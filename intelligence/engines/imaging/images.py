"""Format detection, chest X-ray suitability checks and de-identified pixel export."""

from dataclasses import dataclass, field
from io import BytesIO
from typing import Any

MIN_SIDE = 224
MAX_PIXELS = 50_000_000
MAX_ASPECT = 2.0
_FRONTAL = {"PA", "AP"}
_CHEST = {"CHEST", "THORAX"}


@dataclass
class Inspection:
    """`reasons` block inference; `limitations` must be shown but do not."""

    reasons: list[tuple[str, str]] = field(default_factory=list)
    limitations: list[tuple[str, str]] = field(default_factory=list)
    png: bytes | None = None

    def reject(self, code: str, message: str) -> "Inspection":
        self.reasons.append((code, message))
        return self


def inspect(content: bytes) -> Inspection:
    """Judge the bytes themselves; the filename and declared media type are ignored."""
    if content[128:132] == b"DICM":
        return _dicom(content)
    if content.startswith(b"\x89PNG\r\n\x1a\n") or content.startswith(b"\xff\xd8\xff"):
        return _raster(content)
    return Inspection().reject("UNSUPPORTED_FORMAT", "Content is not DICOM, PNG or JPEG.")


def _raster(content: bytes) -> Inspection:
    import numpy as np
    from PIL import Image, ImageOps

    out = Inspection(
        limitations=[
            ("MODALITY_UNVERIFIED", "Modality rests on the user's declaration only."),
            ("VIEW_UNVERIFIED", "A frontal view cannot be established from this format."),
        ]
    )
    try:
        image: Any = Image.open(BytesIO(content), formats=("PNG", "JPEG"))
        if image.width * image.height > MAX_PIXELS:
            return out.reject("IMAGE_TOO_LARGE", "The image has too many pixels.")
        image.load()
        image = ImageOps.exif_transpose(image)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError):
        return out.reject("CORRUPT_IMAGE", "The image could not be decoded.")
    if image.mode in ("I", "I;16"):
        pixels = np.clip(np.asarray(image), 0, 65535).astype(np.uint16)
    elif image.mode == "L":
        pixels = np.asarray(image)
    else:
        rgb = np.asarray(image.convert("RGB"), dtype=np.int16)
        spread = (rgb.max(axis=2) - rgb.min(axis=2)).mean()
        if spread > 8:
            return out.reject("NOT_GRAYSCALE", "A colour image is not a radiograph.")
        pixels = rgb.mean(axis=2).astype(np.uint8)
    return _pixels(out, pixels)


def _dicom(content: bytes) -> Inspection:
    import numpy as np
    import pydicom

    out = Inspection()
    try:
        ds = pydicom.dcmread(BytesIO(content))
    except Exception:  # pydicom raises many types for malformed files
        return out.reject("CORRUPT_IMAGE", "The DICOM file could not be read.")

    def tag(name: str) -> str:
        return str(ds.get(name, "") or "").strip().upper()

    if tag("Modality") not in ("CR", "DX"):
        out.reject("UNSUPPORTED_MODALITY_TAG", "DICOM Modality is not CR or DX.")
    if not tag("BodyPartExamined"):
        out.limitations.append(("BODY_PART_UNVERIFIED", "BodyPartExamined is not recorded."))
    elif tag("BodyPartExamined") not in _CHEST:
        out.reject("NOT_CHEST", "BodyPartExamined is not chest.")
    if not tag("ViewPosition"):
        out.limitations.append(("VIEW_UNVERIFIED", "ViewPosition is not recorded."))
    elif tag("ViewPosition") not in _FRONTAL:
        out.reject("NOT_FRONTAL", "Only PA and AP views are supported.")
    if tag("BurnedInAnnotation") == "YES":
        out.reject("BURNED_IN_ANNOTATION", "The file declares burned-in annotation.")
    elif tag("BurnedInAnnotation") != "NO":
        out.limitations.append(("BURNED_IN_UNCHECKED", "Burned-in text has not been ruled out."))
    if not (ds.get("PixelSpacing") or ds.get("ImagerPixelSpacing")):
        out.limitations.append(("NO_PIXEL_SPACING", "Physical scale is unknown."))
    photometric = tag("PhotometricInterpretation")
    if photometric not in ("MONOCHROME1", "MONOCHROME2"):
        out.reject("NOT_GRAYSCALE", "PhotometricInterpretation is not monochrome.")
    if int(ds.get("NumberOfFrames", 1) or 1) != 1:
        out.reject("MULTI_FRAME", "Multi-frame images are not supported.")
    if int(ds.get("PixelRepresentation", 0) or 0) != 0:
        out.reject("SIGNED_PIXELS", "Signed pixel data is not supported.")
    if int(ds.get("Rows", 0) or 0) * int(ds.get("Columns", 0) or 0) > MAX_PIXELS:
        return out.reject("IMAGE_TOO_LARGE", "The image has too many pixels.")
    if out.reasons:
        return out
    try:
        pixels = ds.pixel_array
        bits = int(ds.BitsStored)
    except Exception:  # missing pixel data or no decoder for the transfer syntax
        return out.reject("UNDECODABLE_PIXELS", "Pixel data could not be decoded.")
    if pixels.ndim != 2 or not 8 <= bits <= 16:
        return out.reject("UNSUPPORTED_PIXELS", "Expected one 8 to 16 bit grayscale plane.")
    full = (1 << bits) - 1
    pixels = np.minimum(pixels, full).astype(np.float64)
    if photometric == "MONOCHROME1":
        pixels = full - pixels
    out.limitations.append(("WINDOWING_NOT_APPLIED", "Stored values are scaled by bit depth."))
    return _pixels(out, np.rint(pixels * (65535 / full)).astype(np.uint16))


def _pixels(out: Inspection, pixels: Any) -> Inspection:
    """Quality checks, then a PNG holding pixels only: no tags, EXIF or text chunks."""
    from PIL import Image

    height, width = pixels.shape
    if min(height, width) < MIN_SIDE:
        out.reject("LOW_RESOLUTION", f"The shorter side is below {MIN_SIDE} pixels.")
    if max(height, width) / max(min(height, width), 1) > MAX_ASPECT:
        out.reject("CROPPED", "The aspect ratio suggests a cropped image.")
    if pixels.min() == pixels.max():
        out.reject("EMPTY_IMAGE", "The image is a single flat value.")
    out.limitations.append(
        ("CHEST_NOT_VERIFIED", "No check confirms from pixels that this is a chest.")
    )
    if not out.reasons:
        buffer = BytesIO()
        Image.fromarray(pixels.copy()).save(buffer, format="PNG")
        out.png = buffer.getvalue()
    return out
