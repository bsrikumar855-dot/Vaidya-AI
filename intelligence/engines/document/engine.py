"""E03: text, coordinates and raw laboratory rows from digital and scanned documents."""

import re
from typing import Any

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import limitation, record, stable_id
from intelligence.contracts.engine import Readiness
from intelligence.engines.document.labs import LabRow, confirm, parse_row
from intelligence.engines.document.reading import UNREADABLE, Reading, read_pages
from intelligence.engines.ingestion.engine import load_artifact
from vaidya_contracts.models import ClinicalObservation, EngineRequest, ErrorCode, Limitation

COLLECTED = re.compile(
    r"(?:Collected|Collection\s*Date)\s*(?:on)?\s*[:\-]?\s*(\d{4}-\d{2}-\d{2})", re.IGNORECASE
)


def public_page(page: dict[str, Any]) -> dict[str, Any]:
    return {k: page[k] for k in ("page", "text", "source", "blocks")}


class DocumentEngine(BaseEngine):
    engine_id = "E03"
    version = "0.1.0"

    def operations(self) -> dict[str, Operation]:
        return {
            "parse_document": self._parse,
            "ocr_pages": self._ocr,
            "extract_lab_rows": self._labs,
        }

    def check_readiness(self) -> Readiness:
        if self.services.artifacts is None:
            return Readiness(ready=False, reasons=("no artifact store is configured",))
        return Readiness(ready=True)

    def _read(self, request: EngineRequest, *, verify: bool = False) -> tuple[Reading, Outcome]:
        _, data = load_artifact(self.services, request)
        reading = read_pages(data, self.services.cancelled, verify=verify)
        if reading.ocr_missing and len(reading.ocr_missing) == len(reading.pages):
            raise unavailable(
                ErrorCode.MODEL_UNAVAILABLE, "OCR is unavailable and no page has a text layer."
            )
        outcome = Outcome(model=reading.model, limitations=self._limitations(reading))
        if reading.ocr_missing:
            outcome.partial = True
            pages = ", ".join(map(str, reading.ocr_missing))
            outcome.errors.append(
                (ErrorCode.MODEL_UNAVAILABLE, f"OCR unavailable; pages not read: {pages}.")
            )
        if any(p["source"] == "unreadable" or UNREADABLE in p["text"] for p in reading.pages):
            outcome.partial = True
            outcome.errors.append(
                (ErrorCode.OCR_UNREADABLE, "Some pages or regions could not be read.")
            )
        return reading, outcome

    def _limitations(self, reading: Reading) -> list[Limitation]:
        notes = [
            limitation(
                "LAYOUT_HEURISTIC",
                "Rows are grouped by position; multi-column layouts and merged cells are not reconstructed.",
            )
        ]
        if any(p["source"] == "text_layer" for p in reading.pages):
            notes.append(
                limitation(
                    "IMAGES_NOT_OCRED", "Text inside images on pages with a text layer is not read."
                )
            )
        if reading.model:
            notes += [
                limitation(
                    "READABILITY_THRESHOLDS_UNEVALUATED",
                    "OCR score cut-offs are engineering defaults, not evaluated thresholds. Scores are not medical confidence.",
                ),
                limitation(
                    "OCR_MODEL_UNREGISTERED",
                    "The bundled OCR weights have no verified ModelManifest.",
                ),
                limitation(
                    "OCR_MAY_MISS_TEXT",
                    "OCR can misread characters with a high score and can miss faint text entirely.",
                ),
            ]
        return notes

    def _parse(self, request: EngineRequest) -> Outcome:
        reading, outcome = self._read(request)
        rows = sum(parse_row(r) is not None for p in reading.pages for r in p["rows"])
        note = any(
            re.search(r"(?i)\b(history|assessment|impression|complaint|plan|note)\b", p["text"])
            for p in reading.pages
        )
        kind = "LAB_REPORT" if rows >= 2 else "CLINICAL_NOTE" if note else "UNKNOWN"
        outcome.output = {"pages": [public_page(p) for p in reading.pages], "document_type": kind}
        return outcome

    def _ocr(self, request: EngineRequest) -> Outcome:
        outcome = self._parse(request)
        assert outcome.output is not None  # noqa: S101 - narrows the type
        outcome.output["pages"] = [
            p for p in outcome.output["pages"] if p["source"] != "text_layer"
        ]
        return outcome

    def _labs(self, request: EngineRequest) -> Outcome:
        reading, outcome = self._read(request, verify=True)
        artifact_id = request.artifact_ids[0]
        dates = {d for p in reading.pages for d in COLLECTED.findall(p["text"])}
        observed_at = f"{dates.pop()}T00:00:00Z" if len(dates) == 1 else None
        for page in reading.pages:
            checks = page.get("checks")
            others = [[r for raw in c["rows"] if (r := parse_row(raw))] for c in checks or []]
            for raw in page["rows"]:
                row = parse_row(raw)
                if row is None:
                    continue
                if checks is not None:
                    row = confirm(row, others)
                try:
                    finding = self._observation(request, page, row, observed_at)
                except ValueError:  # for example an impossible printed date
                    raise EngineFailure(
                        ErrorCode.MODEL_OUTPUT_INVALID, "A parsed row failed contract validation."
                    ) from None
                outcome.findings.append(finding)
                if row.readability == "UNREADABLE" and not outcome.partial:
                    outcome.partial = True
                    outcome.errors.append(
                        (ErrorCode.OCR_UNREADABLE, "Some values could not be read.")
                    )
        if not outcome.findings:
            outcome.limitations.append(
                limitation(
                    "NO_LAB_ROWS",
                    "No row matched the laboratory row pattern; this does not mean the document has no results.",
                )
            )
        outcome.output = {"artifact_id": str(artifact_id), "row_count": len(outcome.findings)}
        return outcome

    def _observation(
        self, request: EngineRequest, page: dict[str, Any], row: LabRow, observed_at: str | None
    ) -> ClinicalObservation:
        readable = row.readability != "UNREADABLE"
        notes = []
        if page["source"] != "text_layer":
            notes.append(
                limitation(
                    "OCR_SOURCE",
                    "Read by OCR; verify against the image. Decimal points can be lost.",
                )
            )
            notes.append(
                limitation(
                    "OCR_CROSS_CHECKED",
                    "A value is reported only when a second reading of the image agrees. Readings share one OCR model, so both can be wrong. An unagreed unit or range is left empty.",
                )
            )
        if observed_at:
            notes.append(
                limitation(
                    "DATE_ONLY", "Only a collection date was printed; midnight UTC is assumed."
                )
            )
        quantity = None
        if readable and row.value is not None:
            quantity = {
                "value": row.value,
                "unit": row.unit,
                "ucum_unit": None,
                "reference_low": row.low,
                "reference_high": row.high,
            }
        return record(
            ClinicalObservation,
            request,
            self.engine_id,
            self.version,
            id=stable_id("E03", request.artifact_ids[0], page["page"], row.start),
            category="LABORATORY",
            label=row.label,
            code_system=None,
            code=None,
            quantity=quantity,
            text_value=row.text_value if readable else None,
            assertion="PRESENT",
            observed_at=observed_at,
            source_spans=[
                {
                    "artifact_id": str(request.artifact_ids[0]),
                    "page": page["page"],
                    "char_start": row.start,
                    "char_end": row.end,
                    "bounding_box": row.bbox,
                    "quoted_text": page["text"][row.start : row.end],
                }
            ],
            model_run_id=None,
            confidence=None,
            readability=row.readability,
            execution_mode="LIVE",
            limitations=notes,
            requires_review=True,
        )
