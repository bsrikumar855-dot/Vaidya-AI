"""Page text with coordinates: pypdfium2 text layer, rapidocr for pages without one.

A page is {"page", "text", "source", "blocks", "rows"}, plus "checks" (the same page read again
from differently prepared images) when verification of an OCR page was asked for. Page text is the rows joined by newlines,
cells within a row joined by two spaces, so every block and row is addressable by character offset.
"""

import hashlib
import io
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import metadata
from pathlib import Path
from typing import Any

from intelligence.contracts.base import EngineFailure
from intelligence.engines.ingestion.engine import count_pages, sniff
from vaidya_contracts.models import ErrorCode, ModelReference

UNREADABLE = "[UNREADABLE]"
# Recognizer-score cut-offs. NOT derived from an evaluation; declared as a limitation by E03.
MIN_READABLE_SCORE = 0.90
MIN_USABLE_SCORE = 0.60
RENDER_DPI = 200
# The page text comes from a lightly blurred image; blur suppresses scan noise. The radius is
# relative to the page width. The other scales give independent-ish readings used to confirm values.
BLUR_WIDTH_RATIO = 1100
CHECK_SCALES = (0.4, 0.8)

Cell = dict[str, Any]  # text, bbox (dict or None), ocr_confidence (float or None)


@dataclass
class Reading:
    pages: list[dict[str, Any]] = field(default_factory=list)
    model: ModelReference | None = None
    ocr_missing: list[int] = field(default_factory=list)


def read_pages(
    data: bytes, cancelled: Callable[[], bool] = lambda: False, *, verify: bool = False
) -> Reading:
    media_type = sniff(data)
    reading = Reading()
    if media_type == "text/plain":
        lines = data.decode("utf-8").splitlines()
        reading.pages.append(_page(1, [_split_cells(line) for line in lines], "text_layer"))
        return reading
    if media_type not in ("application/pdf", "image/png", "image/jpeg"):
        raise EngineFailure(
            ErrorCode.UNSUPPORTED_MEDIA_TYPE,
            "Text extraction supports PDF, PNG, JPEG and plain text.",
        )
    count_pages(media_type, data)  # enforces page, pixel and corruption limits
    if media_type != "application/pdf":
        from PIL import Image

        _ocr_into(reading, 1, Image.open(io.BytesIO(data)).convert("RGB"), verify, cancelled)
        return reading

    import pypdfium2 as pdfium  # type: ignore[import-untyped]

    pdf = pdfium.PdfDocument(data)
    try:
        for index in range(len(pdf)):
            if cancelled():
                raise EngineFailure(ErrorCode.CANCELLED, "The run was cancelled.")
            page = pdf[index]
            rows = _text_layer(page)
            if rows is not None:
                reading.pages.append(_page(index + 1, rows, "text_layer"))
                continue
            width, height = page.get_size()
            scale = RENDER_DPI / 72
            if width * height * scale * scale > 40_000_000:
                raise EngineFailure(ErrorCode.PAYLOAD_TOO_LARGE, "Page or pixel limit exceeded.")
            image = page.render(scale=scale).to_pil().convert("RGB")
            _ocr_into(reading, index + 1, image, verify, cancelled)
    finally:
        pdf.close()
    return reading


def _split_cells(line: str) -> list[Cell]:
    parts = [p.strip() for p in line.replace("\t", "  ").split("  ")]
    return [{"text": p, "bbox": None, "ocr_confidence": None} for p in parts if p]


def _page(number: int, rows: list[list[Cell]], source: str) -> dict[str, Any]:
    text_rows: list[dict[str, Any]] = []
    offset = 0
    for cells in (r for r in rows if r):
        line = "  ".join(c["text"] for c in cells)
        text_rows.append({"start": offset, "end": offset + len(line), "cells": cells})
        offset += len(line) + 1
    return {
        "page": number,
        "text": "\n".join("  ".join(c["text"] for c in r["cells"]) for r in text_rows),
        "source": source,
        "blocks": [c for r in text_rows for c in r["cells"]],
        "rows": text_rows,
    }


def _rows(
    boxes: Sequence[tuple[float, float, float, float, str, float | None]],
    slope: float = 0.0,
) -> list[list[Cell]]:
    """Group (left, top, right, bottom, text, score) boxes, normalised to 0..1, into reading rows.

    `slope` is the page skew (rise per unit of x, in the same normalised units).
    """

    def level(b: tuple[float, float, float, float, str, float | None]) -> float:
        return (b[1] + b[3]) / 2 - slope * (b[0] + b[2]) / 2

    rows: list[list[tuple[float, float, float, float, str, float | None]]] = []
    for box in sorted(boxes, key=level):
        if rows:
            last = rows[-1][0]
            if abs(level(box) - level(last)) < 0.6 * min(box[3] - box[1], last[3] - last[1]):
                rows[-1].append(box)
                continue
        rows.append([box])

    def clamp(v: float) -> float:
        return round(min(1.0, max(0.0, v)), 6)

    return [
        [
            {
                "text": text,
                "bbox": {
                    "x": clamp(left),
                    "y": clamp(top),
                    "width": clamp(right - left),
                    "height": clamp(bottom - top),
                },
                "ocr_confidence": score,
            }
            for left, top, right, bottom, text, score in sorted(row, key=lambda b: b[0])
        ]
        for row in rows
    ]


def _text_layer(page: Any) -> list[list[Cell]] | None:
    """Rows from the text layer, or None when it is absent, garbled or the page needs OCR."""
    if page.get_rotation():
        return None  # text-layer coordinates are unrotated; OCR sees the page as displayed
    textpage = page.get_textpage()
    full = textpage.get_text_range().strip()
    if len(full) < 10:
        return None
    plain = sum(
        c.isalnum() or c.isspace() or c in ".,:;-+/%()<>=*#'\"?!_&[]|\u2014\u2013°µ" for c in full
    )
    if plain / len(full) < 0.9:
        return None
    x0, y0, x1, y1 = page.get_bbox()
    width, height = x1 - x0, y1 - y0
    if len(full) < 200:
        import pypdfium2.raw as raw  # type: ignore[import-untyped]

        for obj in page.get_objects(filter=[raw.FPDF_PAGEOBJ_IMAGE]):
            left, bottom, right, top = obj.get_bounds()
            if (right - left) * (top - bottom) > 0.5 * width * height:
                return None  # a stamp over a full-page scan
    boxes = []
    for i in range(textpage.count_rects()):
        left, bottom, right, top = textpage.get_rect(i)
        text = " ".join(textpage.get_text_bounded(left, bottom, right, top).split())
        if text:
            boxes.append(
                (
                    (left - x0) / width,
                    (y1 - top) / height,
                    (right - x0) / width,
                    (y1 - bottom) / height,
                    text,
                    None,
                )
            )
    return _rows(boxes) or None


@lru_cache(maxsize=1)
def _ocr_engine() -> tuple[Any, ModelReference]:
    import rapidocr_onnxruntime  # type: ignore[import-untyped]

    weights = sorted((Path(rapidocr_onnxruntime.__file__).parent / "models").glob("*rec*.onnx"))
    reference = ModelReference.model_validate(
        {
            "model_id": "rapidocr-ppocrv4",
            "version": metadata.version("rapidocr-onnxruntime"),
            "checksum_sha256": hashlib.sha256(weights[0].read_bytes()).hexdigest()
            if weights
            else None,
            "provider": "local",
        }
    )
    # text_score=0 keeps weak regions so they can be reported as unreadable instead of vanishing.
    return rapidocr_onnxruntime.RapidOCR(text_score=0.0), reference


def _views(image: Any) -> tuple[Any, list[Any]]:
    """The image the page text is read from, and the images that values are checked against."""
    from PIL import Image, ImageFilter

    gray = image.convert("L")
    primary = gray.filter(ImageFilter.GaussianBlur(image.width / BLUR_WIDTH_RATIO))
    checks = [
        gray.resize(
            (max(1, round(image.width * f)), max(1, round(image.height * f))),
            Image.Resampling.BICUBIC,
        )
        for f in CHECK_SCALES
    ]
    return primary.convert("RGB"), [c.convert("RGB") for c in checks]


def _skew(quads: Sequence[Any]) -> float:
    """Median pixel slope of the top edges of wide text boxes; 0 when there are too few."""
    slopes = sorted(
        (q[1][1] - q[0][1]) / (q[1][0] - q[0][0])
        for q in quads
        if q[1][0] - q[0][0] > 3 * abs(q[3][1] - q[0][1])
    )
    return float(slopes[len(slopes) // 2]) if len(slopes) >= 3 else 0.0


def _recognise(engine: Any, image: Any) -> list[list[Cell]]:
    import numpy

    result, _ = engine(numpy.asarray(image)[:, :, ::-1])  # BGR
    boxes = []
    for quad, text, score in result or []:
        xs, ys = [p[0] / image.width for p in quad], [p[1] / image.height for p in quad]
        value = float(score)
        kept = " ".join(str(text).split()) if value >= MIN_USABLE_SCORE else ""
        boxes.append((min(xs), min(ys), max(xs), max(ys), kept or UNREADABLE, round(value, 4)))
    slope = _skew([quad for quad, _, _ in result or []]) * image.width / image.height
    return _rows(boxes, slope)


def _ocr_into(
    reading: Reading, number: int, image: Any, verify: bool, cancelled: Callable[[], bool]
) -> None:
    try:
        engine, reference = _ocr_engine()
        primary, others = _views(image)
        rows = _recognise(engine, primary)
        checks = []
        for view in others if verify else []:
            if cancelled():
                break
            checks.append(_page(number, _recognise(engine, view), "ocr"))
    except Exception:  # missing package, weights or runtime: the page is reported, never guessed
        reading.ocr_missing.append(number)
        reading.pages.append(_page(number, [], "unreadable"))
        return
    if cancelled():
        raise EngineFailure(ErrorCode.CANCELLED, "The run was cancelled.")
    reading.model = reference
    readable = any(c["text"] != UNREADABLE for r in rows for c in r)
    page = _page(number, rows, "ocr" if readable else "unreadable")
    if verify:
        page["checks"] = checks
    reading.pages.append(page)
