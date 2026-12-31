"""UCUM unit and LOINC code lookup over release files the operator supplies.

Nothing is bundled or downloaded. Every answer names the release version and the file digest.
LOINC requires accepting its licence; its files must never be committed.
"""

import csv
import hashlib
import io
import re
import xml.etree.ElementTree as ET  # nosec B405 - types only; defusedxml parses
from dataclasses import dataclass
from pathlib import Path

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

MAX_BYTES = 500_000_000


class TerminologyError(ValueError):
    pass


@dataclass(frozen=True)
class Release:
    system: str
    version: str
    sha256: str


@dataclass(frozen=True)
class Unit:
    code: str
    release: Release


@dataclass(frozen=True)
class LoincTerm:
    code: str
    long_common_name: str
    component: str
    property: str
    time_aspect: str
    system: str
    scale: str
    method: str
    status: str
    example_ucum_units: str
    release: Release


def _read(path: Path) -> bytes:
    if not path.is_file():
        raise TerminologyError(f"terminology file not found: {path.name}")
    if path.stat().st_size > MAX_BYTES:
        raise TerminologyError("terminology file is too large")
    return path.read_bytes()


class UcumTable:
    """Validates codes built from "." and "/" terms with prefixes, exponents and annotations.

    Parentheses are not supported: such a code is reported as unknown, not guessed. This is a
    lookup, not a unit conversion.
    """

    def __init__(self, path: Path) -> None:
        raw = _read(path)
        if b"<!ENTITY" in raw:
            raise TerminologyError("UCUM file declares XML entities; rejected")
        try:
            root = fromstring(raw)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise TerminologyError("UCUM file is not readable XML") from exc
        self._prefixes: set[str] = set()
        self._units: dict[str, bool] = {}  # code -> accepts a prefix
        for node in root:
            tag, code = node.tag.rsplit("}", 1)[-1], node.get("Code")
            if not code:
                continue
            if tag == "prefix":
                self._prefixes.add(code)
            elif tag in ("base-unit", "unit"):
                self._units[code] = tag == "base-unit" or node.get("isMetric") == "yes"
        version = root.get("version")
        if not version or not self._units:
            raise TerminologyError("UCUM file has no version or no units")
        self.release = Release("UCUM", version, hashlib.sha256(raw).hexdigest())

    def _atom(self, atom: str) -> bool:
        if atom in self._units:
            return True
        return any(
            atom.startswith(p) and self._units.get(atom[len(p) :], False) for p in self._prefixes
        )

    def _term(self, term: str) -> bool:
        bare = re.sub(r"\{[!-z|~]*\}", "", term)  # annotations carry no meaning
        if not bare:
            return bare != term
        if bare.isdigit() or self._atom(bare):
            return True
        exponent = re.fullmatch(r"(.*?[^0-9+-])[+-]?\d+", bare)
        return exponent is not None and self._atom(exponent[1])

    def lookup(self, code: str) -> Unit | None:
        """The unit if every term is in this release. Case-sensitive, as UCUM is."""
        if not code or len(code) > 100 or any(c.isspace() for c in code):
            return None
        terms = re.split(r"[./](?![^{}]*\})", code.removeprefix("/"))
        return Unit(code, self.release) if all(self._term(t) for t in terms) else None


_COLUMNS = (
    "LOINC_NUM",
    "LONG_COMMON_NAME",
    "COMPONENT",
    "PROPERTY",
    "TIME_ASPCT",
    "SYSTEM",
    "SCALE_TYP",
    "METHOD_TYP",
    "STATUS",
    "EXAMPLE_UCUM_UNITS",
)


class LoincTable:
    """Exact lookup by code over the release's main CSV (Loinc.csv).

    The CSV does not state its release, so the operator must give the version.
    """

    def __init__(self, path: Path, *, version: str) -> None:
        if not version.strip():
            raise TerminologyError("a LOINC release version is required")
        raw = _read(path)
        try:
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
            missing = set(_COLUMNS) - set(reader.fieldnames or [])
            if missing:
                raise TerminologyError(f"LOINC file lacks columns: {', '.join(sorted(missing))}")
            self._rows: dict[str, tuple[str, ...]] = {}
            for row in reader:
                values = tuple(row[c] or "" for c in _COLUMNS)
                if values[0] in self._rows:
                    raise TerminologyError("LOINC file repeats a code")
                self._rows[values[0]] = values
        except (UnicodeDecodeError, csv.Error) as exc:
            raise TerminologyError("LOINC file is not readable UTF-8 CSV") from exc
        if not self._rows:
            raise TerminologyError("LOINC file has no rows")
        self.release = Release("LOINC", version.strip(), hashlib.sha256(raw).hexdigest())

    def lookup(self, code: str) -> LoincTerm | None:
        """The term for an exact code, with its status; deprecated terms are not hidden."""
        row = self._rows.get(code.strip())
        if row is None:
            return None
        num, name, component, prop, time, system, scale, method, status, units = row
        return LoincTerm(
            num, name, component, prop, time, system, scale, method, status, units, self.release
        )
