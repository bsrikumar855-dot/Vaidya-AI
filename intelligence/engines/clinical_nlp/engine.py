"""E04: rule-based entity mentions and assertion status. No trained NER model is involved."""

from typing import Any
from uuid import UUID

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome
from intelligence.contracts.build import dump, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.clinical_nlp.rules import mentions
from vaidya_contracts.models import ClinicalEntity, EngineRequest, ErrorCode, Limitation


def _limitations() -> list[Limitation]:
    return [
        limitation(
            "RULE_BASED_NER",
            "Entities come from a small hand-written lexicon and context rules, not a trained NER model. Terms outside the lexicon are missed.",
        ),
        limitation("ENGLISH_ONLY", "Only English text is supported."),
    ]


def _pages(request: EngineRequest) -> list[tuple[UUID, int | None, str]]:
    pages = request.payload.get("pages")
    if not isinstance(pages, list) or not pages:
        raise InputValidationError("payload.pages must be a non-empty list")
    result = []
    for page in pages:
        if not isinstance(page, dict) or not isinstance(page.get("text"), str):
            raise InputValidationError("each page needs artifact_id, page and text")
        for key, expected in (("workspace_id", request.workspace_id), ("case_id", request.case_id)):
            if key in page and str(page[key]) != str(expected):
                raise InputValidationError("a page belongs to another workspace or case")
        number = page.get("page")
        if number is not None and (type(number) is not int or number < 1):
            raise InputValidationError("page numbers are positive integers")
        try:
            artifact_id = UUID(str(page.get("artifact_id")))
        except ValueError:
            raise InputValidationError("each page needs a valid artifact_id") from None
        result.append((artifact_id, number, page["text"]))
    return result


class ClinicalNLPEngine(BaseEngine):
    engine_id = "E04"
    version = "0.1.0-rules"

    def operations(self) -> dict[str, Operation]:
        # Both return mentions with assertions: an entity without its context would read as present.
        return {"extract_entities": self._run, "assert_status": self._run}

    def _run(self, request: EngineRequest) -> Outcome:
        pages = _pages(request)
        letters = [c for _, _, text in pages for c in text if c.isalpha()]
        if letters and sum(c.isascii() for c in letters) / len(letters) < 0.8:
            raise EngineFailure(
                ErrorCode.VALIDATION_FAILED, "The text is not in a supported language (English)."
            )
        entities: list[dict[str, Any]] = []
        for artifact_id, number, text in pages:
            for start, end, kind, status in mentions(text):
                entity = record(
                    ClinicalEntity,
                    request,
                    self.engine_id,
                    self.version,
                    id=stable_id("E04", artifact_id, number, start, end),
                    artifacts=[artifact_id],
                    entity_type=kind,
                    text=text[start:end],
                    assertion=status,
                    normalized_code_system=None,
                    normalized_code=None,
                    source_span={
                        "artifact_id": str(artifact_id),
                        "page": number,
                        "char_start": start,
                        "char_end": end,
                        "bounding_box": None,
                        "quoted_text": text[start:end],
                    },
                    confidence=None,
                    execution_mode="LIVE",
                    limitations=_limitations()[:1],
                    requires_review=True,
                )
                entities.append(dump(entity))
        return Outcome(output={"entities": entities}, limitations=_limitations())
