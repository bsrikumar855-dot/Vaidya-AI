"""Laboratory rows from page rows. Deterministic parsing; nothing is inferred or completed."""

import re
from dataclasses import dataclass
from typing import Any

from intelligence.engines.document.reading import UNREADABLE

NUM = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"
UNIT = r"(?:x?10\^\d+/[A-Za-zµμ]+|%|[A-Za-zµμ][A-Za-z0-9µμ/^*.²]*(?:/1\.73\s?m(?:\^?2|²))?)"
RANGE = rf"[\(\[]?\s*(?:(?P<low>{NUM})\s*[-\u2013]\s*(?P<high>{NUM})|(?P<op>[<>]=?)\s*(?P<bound>{NUM}))\s*[\)\]]?"
FLAG = r"(?:\s*(?:\b[HL]\b|\*))?"
VALUE = re.compile(
    rf"^(?P<cmp>[<>]=?)?\s*(?P<value>{NUM}){FLAG}(?:\s*(?P<unit>{UNIT}))?{FLAG}(?:\s*{RANGE})?{FLAG}$"
)
# A unit and range with no readable number in front: the value is there on paper but not readable.
NO_VALUE = re.compile(rf"^(?:\S{{0,8}}\s+)?(?P<unit>{UNIT})\s+{RANGE}{FLAG}$")
ONE_CELL = re.compile(rf"^(?P<label>.*?[A-Za-z\)]):?\s+(?P<rest>(?:[<>]=?\s*)?{NUM}.*)$")
NOT_A_TEST = re.compile(
    r"^(age|dob|date|d\.o\.b|mrn|uhid|patient|name|phone|tel|mobile|page|address|sample|collected|reported|id)\b",
    re.IGNORECASE,
)


@dataclass
class LabRow:
    label: str
    value: float | None
    unit: str
    low: float | None
    high: float | None
    text_value: str | None
    readability: str
    start: int
    end: int
    bbox: dict[str, float] | None


def _number(text: str) -> float:
    return float(text.replace(",", ""))


def _union(boxes: list[dict[str, float]]) -> dict[str, float] | None:
    if not boxes:
        return None
    x, y = min(b["x"] for b in boxes), min(b["y"] for b in boxes)
    right = max(b["x"] + b["width"] for b in boxes)
    bottom = max(b["y"] + b["height"] for b in boxes)
    return {
        "x": x,
        "y": y,
        "width": round(min(1 - x, right - x), 6),
        "height": round(min(1 - y, bottom - y), 6),
    }


def parse_row(row: dict[str, Any]) -> LabRow | None:
    cells = row["cells"]
    texts = [c["text"] for c in cells]
    if len(cells) > 1:
        label, rest = texts[0].rstrip(" :"), " ".join(texts[1:])
    elif match := ONE_CELL.match(texts[0]):
        label, rest = match["label"], match["rest"]
    else:
        return None
    if label == UNREADABLE or not re.search(r"[A-Za-z]{2}", label) or NOT_A_TEST.match(label):
        return None
    scores = [c["ocr_confidence"] for c in cells if c["ocr_confidence"] is not None]
    found = VALUE.match(rest)
    low = high = value = None
    text_value = None
    unit = ""
    if found and UNREADABLE not in rest:
        has_range = bool(found["low"] or found["bound"])
        unit = found["unit"] or ""
        dose = ("mg", "mcg", "g", "ml", "iu", "units", "\u00b5g", "years", "year", "yrs")
        if not has_range and (not unit or unit.lower() in dose):
            return None
        if found["cmp"]:
            text_value = f"{found['cmp']}{found['value']}"
        else:
            value = _number(found["value"])
        # OCR can drop a decimal point with a high score, and no score threshold has been
        # evaluated, so nothing read by OCR is ever READABLE.
        readability = "UNCERTAIN" if scores else "READABLE"
        if value is not None and not abs(value) < 1e12:
            value, readability = None, "UNREADABLE"
        bounds = (found["low"], found["high"], found["bound"])
        if scores and "." not in found["value"] and any("." in b for b in bounds if b):
            # "28" beside a range of "3.5-5.1" is likely a lost decimal point: withhold it.
            value, text_value, readability = None, None, "UNREADABLE"
    else:
        # Without a unit or range next to it, a garbled cell is not known to be a lab row.
        found = NO_VALUE.match(rest)
        if not found and not (len(cells) > 1 and UNREADABLE in rest):
            return None
        unit = (found["unit"] or "") if found else ""
        readability = "UNREADABLE"
    if found:
        if found["low"]:
            low, high = _number(found["low"]), _number(found["high"])
        elif found["bound"]:
            bound = _number(found["bound"])
            low, high = (bound, None) if found["op"].startswith(">") else (None, bound)
    return LabRow(
        label,
        value,
        unit,
        low,
        high,
        text_value,
        readability,
        row["start"],
        row["end"],
        _union([c["bbox"] for c in cells if c["bbox"]]),
    )
