"""Laboratory rows from page rows. Deterministic parsing; nothing is inferred or completed."""

import re
from collections.abc import Sequence
from dataclasses import dataclass, replace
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
LOST_POINT = re.compile(r"^0\d")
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
    dotless: bool = False  # the value was printed or read without a decimal point
    decimals_nearby: bool = False  # a bound was read with one, even if the range was rejected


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


def _misread_range(found: re.Match[str], scores: list[float]) -> bool:
    """OCR only: a bound such as "04", or a low bound not below the high one."""
    groups = found.groupdict()
    low, high, bound = groups.get("low"), groups.get("high"), groups.get("bound")
    if not scores:
        return False
    if any(LOST_POINT.match(b) for b in (low, high, bound) if b):
        return True
    return bool(low and high) and _number(str(low)) >= _number(str(high))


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
        # "09" is not how numbers are printed: a decimal point was lost.
        bad_value = bool(scores) and bool(LOST_POINT.match(found["value"]))
        bad_range = _misread_range(found, scores)
        dotless = "." not in found["value"]
        if bad_value or (
            dotless and (bad_range or (scores and any("." in b for b in bounds if b)))
        ):
            # "28" beside a range of "3.5-5.1" is likely a lost decimal point: withhold it.
            value, text_value, readability = None, None, "UNREADABLE"
    else:
        # Without a unit or range next to it, a garbled cell is not known to be a lab row.
        found = NO_VALUE.match(rest)
        if not found and not (len(cells) > 1 and UNREADABLE in rest):
            return None
        unit = (found["unit"] or "") if found else ""
        readability = "UNREADABLE"
        bad_range = found is not None and _misread_range(found, scores)
    if found and not (scores and bad_range):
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
        bool(found and "value" in found.re.groupindex and "." not in found["value"]),
        bool(found and any("." in (found[g] or "") for g in ("low", "high", "bound"))),
    )


def _same_line(row: LabRow, others: Sequence[LabRow]) -> LabRow | None:
    """The row at the same height on another reading of the page. Labels are not compared."""
    if row.bbox is None:
        return None
    centre = row.bbox["y"] + row.bbox["height"] / 2
    near = [
        (abs(o.bbox["y"] + o.bbox["height"] / 2 - centre), i)
        for i, o in enumerate(others)
        if o.bbox
    ]
    if not near:
        return None
    distance, index = min(near)
    return others[index] if distance < 0.6 * row.bbox["height"] else None


def confirm(row: LabRow, readings: Sequence[Sequence[LabRow]]) -> LabRow:
    """Keep only what another reading of the same OCR page agrees on. Nothing is ever replaced.

    A value needs at least one agreeing reading and no differing one. A unit or range that the
    readings do not agree on is dropped. Readings share one OCR model, so agreement lowers the
    risk of a wrong value without removing it.
    """
    seen = [match for rows in readings if (match := _same_line(row, rows))]
    units = {o.unit for o in seen if o.unit}
    ranges = {(o.low, o.high) for o in seen if (o.low, o.high) != (None, None)}
    row = replace(
        row,
        unit=row.unit if units == {row.unit} else "",
        low=row.low if ranges == {(row.low, row.high)} else None,
        high=row.high if ranges == {(row.low, row.high)} else None,
    )
    if row.readability == "UNREADABLE":
        return row
    read = {(o.value, o.text_value) for o in seen if (o.value, o.text_value) != (None, None)}
    lost_point = row.dotless and any(o.decimals_nearby for o in seen)
    if read != {(row.value, row.text_value)} or lost_point:
        return replace(row, value=None, text_value=None, readability="UNREADABLE")
    return row
