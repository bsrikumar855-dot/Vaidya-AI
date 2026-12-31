"""E18: rule-based conflicts. Every member is kept; nothing picks a winner."""

from itertools import combinations
from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import dump, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.multimodal_fusion.engine import concept_groups
from intelligence.engines.safety.inputs import many, one
from vaidya_contracts.models import (
    Citation,
    ClinicalClaim,
    ClinicalObservation,
    Contradiction,
    EngineRequest,
    ErrorCode,
)

CLINICAL_CHECKS = [
    "assertion PRESENT/ABSENT for the same concept and time",
    "different quantity (same unit) or result text for the same concept and time",
    "living measurement dated after a recorded death",
]
_DEATH = {"death", "date of death", "deceased", "patient deceased"}


class ContradictionEngine(BaseEngine):
    engine_id = "E18"

    def operations(self) -> dict[str, Operation]:
        return {
            "detect_clinical": self.detect_clinical,
            "detect_literature": self.detect_literature,
        }

    def detect_clinical(self, request: EngineRequest) -> Outcome:
        observations = many(request, "observations", ClinicalObservation)
        notes: dict[str, str] = {}
        found: list[Contradiction] = []
        # The same grouping as E16, so a disagreement it links is never lost here.
        concept = {o.id: key for key, _, group in concept_groups(observations) for o in group}
        for a, b in combinations(observations, 2):
            if a.id == b.id:
                continue
            modality = (a.category.value == "IMAGING") != (b.category.value == "IMAGING")
            kind = "CROSS_MODAL" if modality else "CLINICAL"
            if temporal := _after_death(a, b):
                found.append(self._make(request, "TEMPORAL", [a, b], temporal, "HIGH"))
                continue
            if concept[a.id] != concept[b.id]:
                continue
            if a.observed_at and b.observed_at:
                if a.observed_at != b.observed_at:
                    continue  # a change over time is not a contradiction
            else:
                notes["TIME_UNKNOWN"] = "Some compared observations have no date."
            if {a.assertion.value, b.assertion.value} == {"PRESENT", "ABSENT"}:
                text = f"{a.label}: recorded both present and absent."
                found.append(self._make(request, kind, [a, b], text, "HIGH"))
                continue
            if a.assertion != b.assertion:
                continue
            if a.readability.value != "READABLE" or b.readability.value != "READABLE":
                notes["UNREADABLE_NOT_COMPARED"] = "Unreadable or uncertain values were skipped."
                continue
            if a.quantity and b.quantity:
                units = [q.ucum_unit or q.unit for q in (a.quantity, b.quantity)]
                if units[0] != units[1]:
                    notes["UNIT_MISMATCH_NOT_COMPARED"] = "Values in different units were skipped."
                elif a.quantity.value != b.quantity.value:
                    text = f"{a.label}: two different values."
                    found.append(self._make(request, kind, [a, b], text, "MODERATE"))
            elif (
                a.category.value in ("LABORATORY", "VITAL_SIGN", "IMAGING")
                and a.text_value
                and b.text_value
                and _norm(a.text_value) != _norm(b.text_value)
            ):
                text = f"{a.label}: two different results."
                found.append(self._make(request, kind, [a, b], text, "MODERATE"))
        return Outcome(
            output={"contradictions": [dump(c) for c in found], "checks_run": CLINICAL_CHECKS},
            limitations=[limitation(c, m) for c, m in notes.items()],
            requires_review=True,
        )

    def detect_literature(self, request: EngineRequest) -> Outcome:
        claim = one(request, ClinicalClaim, request.payload.get("claim"))
        unassessed = False
        sides: list[list[Citation]] = []
        for key, stance in (("supporting", "SUPPORTS"), ("contradicting", "CONTRADICTS")):
            citations = many(request, key, Citation)
            unassessed |= any(c.stance.value == "UNASSESSED" for c in citations)
            sides.append(
                [
                    c
                    for c in citations
                    if c.stance.value == stance and c.integrity_status.value == "VALID"
                ]
            )
        found: list[Contradiction] = []
        if sides[0] and sides[1]:
            members = sorted({c.evidence_chunk_id for side in sides for c in side}, key=str)
            kind = "EVIDENCE_CHUNK"
            if len(members) < 2:  # one passage cited both ways
                members, kind = [*members, claim.id], "MIXED"
            found.append(
                self._build(
                    request,
                    "LITERATURE",
                    members,
                    kind,
                    "Cited passages both support and contradict the claim.",
                    "MODERATE",
                    "LIVE",
                )
            )
        return Outcome(
            output={
                "contradictions": [dump(c) for c in found],
                "checks_run": ["stance conflict between integrity-checked citations"],
            },
            partial=unassessed,
            errors=[(ErrorCode.MODEL_UNAVAILABLE, "Some citations have no assessed stance.")]
            if unassessed
            else [],
            limitations=[
                limitation(
                    "LITERATURE_PARTIALLY_CHECKED", "Unassessed citations were not compared."
                )
            ]
            if unassessed
            else [],
        )

    def _make(
        self,
        request: EngineRequest,
        kind: str,
        pair: list[ClinicalObservation],
        description: str,
        severity: str,
    ) -> Contradiction:
        modes = {o.execution_mode.value for o in pair}
        if "UNAVAILABLE" in modes:
            raise InputValidationError("unavailable observations cannot be compared")
        mode = "FIXTURE" if "FIXTURE" in modes else "LIVE"
        ids = [o.id for o in pair]
        return self._build(request, kind, ids, "OBSERVATION", description, severity, mode)

    def _build(
        self,
        request: EngineRequest,
        kind: str,
        members: list[Any],
        member_kind: str,
        description: str,
        severity: str,
        mode: str,
    ) -> Contradiction:
        return record(
            Contradiction,
            request,
            self.engine_id,
            self.version,
            id=stable_id(request.workspace_id, request.case_id, kind, *sorted(map(str, members))),
            parents=list(members),
            contradiction_type=kind,
            member_ids=[str(m) for m in members],
            member_kind=member_kind,
            description=description,
            severity=severity,
            resolution="UNRESOLVED",
            resolved_by_review_id=None,
            execution_mode=mode,
            limitations=[],
            requires_review=True,
        )


def _norm(text: str) -> str:
    return " ".join(text.casefold().split())


def _after_death(a: ClinicalObservation, b: ClinicalObservation) -> str | None:
    for death, other in ((a, b), (b, a)):
        if (
            _norm(death.label) in _DEATH
            and death.assertion.value == "PRESENT"
            and other.category.value == "VITAL_SIGN"
            and death.observed_at
            and other.observed_at
            and other.observed_at > death.observed_at
        ):
            return f"{other.label} is dated after a recorded death."
    return None
