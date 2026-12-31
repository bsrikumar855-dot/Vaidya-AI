"""Licence gate, chunking, quality tier and contract records, shared by E07 and E08."""

import json
import re
from collections.abc import Sequence
from typing import Any

from intelligence.contracts.build import now, provenance, record, sha256_text, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.providers.literature import terms_verified
from intelligence.providers.literature.text import sanitize
from vaidya_contracts.models import EngineRequest, EvidenceChunk, EvidenceSource

MAX_CHARS = 2_000_000
CHUNK_CHARS = 1200
_OPEN = re.compile(r"(?i)^(cc0|cc[ -]by([ -](nc|nd|sa))*([ -]\d\.\d( igo)?)?|public[ -]domain)$")
_HEADING = re.compile(r"^(?:#{1,6}\s+(?P<md>.+)|(?P<label>[A-Z][A-Z &/]{2,40}):(?=\s|$))")
_TIERS = (
    ("GUIDELINE", ("practice guideline", "guideline")),
    ("SYSTEMATIC_REVIEW", ("systematic review", "systematic-review", "meta-analysis")),
    ("RCT", ("randomized controlled trial", "randomised controlled trial")),
    ("OBSERVATIONAL", ("observational study",)),
    ("CASE_REPORT", ("case reports", "case-report")),
)


_GUIDELINE_SOURCES = ("WHO", "NICE")


def may_store_text(source_system: str, licence: str | None) -> bool:
    """Passages are stored only under a recorded open licence. NICE forbids any AI use.

    Guideline publishers also need their terms verified in the source register.
    """
    if source_system in _GUIDELINE_SOURCES and not terms_verified(source_system):
        return False
    if source_system == "NICE" or not licence:
        return False
    return bool(_OPEN.match(licence.strip()))


def quality_tier(publication_types: Sequence[str], source_system: str) -> str:
    """From publication metadata only; anything unrecognised is UNGRADED."""
    found = {t.strip().lower() for t in publication_types}
    for tier, names in _TIERS:
        if found.intersection(names):
            return tier
    return "REFERENCE" if source_system in ("DAILYMED", "MEDLINEPLUS") else "UNGRADED"


def build_source(
    request: EngineRequest, engine: str, version: str, data: dict[str, Any], text: str
) -> EvidenceSource:
    """A source record. Its id changes when the content changes, so old versions are kept."""
    try:
        title = sanitize(str(data["title"]))
        external_id, system = str(data["external_id"]), str(data["source_system"])
        url = str(data["url"])
        if not url.startswith(("https://", "http://")):
            raise InputValidationError("source url must be http(s)")
        digest = sha256_text(text or title)
        return record(
            EvidenceSource,
            request,
            engine,
            version,
            id=stable_id("source", system, external_id, data.get("source_version"), digest),
            artifacts=[],
            source_system=system,
            external_id=external_id,
            title=title,
            url=url,
            published_at=data.get("published_at"),
            source_version=data.get("source_version"),
            license=data.get("license"),
            retracted=data.get("retracted"),
            retrieved_at=now(),
            content_sha256=digest,
        )
    except InputValidationError:
        raise
    except Exception as exc:  # contract or type error; do not echo the content
        raise InputValidationError(f"invalid source record ({type(exc).__name__})") from exc


def spans(text: str) -> list[tuple[int, int, str | None]]:
    """(start, end, section): one chunk per section, split at sentence ends when long."""
    found: list[tuple[int, int, str | None]] = []
    section: str | None = None
    start = position = 0

    def close(end: int) -> None:
        a = start
        while a < end:
            b = min(end, a + CHUNK_CHARS)
            if b < end:
                cut = max(text.rfind(mark, a, b) for mark in (". ", "\n"))
                if cut <= a:
                    cut = text.rfind(" ", a, b)
                b = cut + 1 if cut > a else b
            piece = text[a:b]
            if piece.strip():
                left = a + len(piece) - len(piece.lstrip())
                found.append((left, a + len(piece.rstrip()), section))
            a = b

    for line in text.split("\n"):
        heading = _HEADING.match(line)
        if heading:
            close(position)
            start, section = position, (heading["md"] or heading["label"]).strip()
        position += len(line) + 1
    close(len(text))
    return found


def build_chunks(
    request: EngineRequest,
    engine: str,
    version: str,
    source: EvidenceSource,
    text: str,
    tier: str,
    publication_types: Sequence[str] = (),
) -> list[EvidenceChunk]:
    """Each chunk is exactly text[char_start:char_end] of the sanitized source text."""
    notes = json.dumps({"publication_types": list(publication_types)})
    try:
        return [
            record(
                EvidenceChunk,
                request,
                engine,
                version,
                id=stable_id("chunk", source.id, a, b),
                provenance=provenance(engine, version, parents=[source.id], notes=notes),
                evidence_source_id=source.id,
                text=text[a:b],
                text_sha256=sha256_text(text[a:b]),
                section=section,
                char_start=a,
                char_end=b,
                quality_tier=tier,
                retrieval=None,
            )
            for a, b, section in spans(text)
        ]
    except Exception as exc:
        raise InputValidationError(f"invalid chunk record ({type(exc).__name__})") from exc
