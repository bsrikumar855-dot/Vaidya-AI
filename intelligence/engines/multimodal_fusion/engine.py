"""E16: link observations by exact code or exact label. No concept map exists, so no synonyms."""

from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import limitation
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.evidence_graph.records import records
from vaidya_contracts.models import ClinicalObservation, EngineRequest, Limitation

DEFAULT_WINDOW_DAYS = 30
Obs = ClinicalObservation


def concept_groups(observations: list[Obs]) -> list[tuple[str, str, list[Obs]]]:
    """(concept, match method, members). An uncoded label joins a coded group only if unambiguous."""
    groups: dict[str, list[Obs]] = {}
    label_codes: dict[str, set[str]] = {}
    for o in observations:
        if o.code and o.code_system:
            key = f"{o.code_system.value}:{o.code}"
            groups.setdefault(key, []).append(o)
            label_codes.setdefault(_norm(o.label), set()).add(key)
    for o in observations:
        if not (o.code and o.code_system):
            codes = label_codes.get(_norm(o.label), set())
            key = next(iter(codes)) if len(codes) == 1 else f"label:{_norm(o.label)}"
            groups.setdefault(key, []).append(o)
    return [
        (key, "label" if any(not o.code for o in members) else "code", members)
        for key, members in sorted(groups.items())
    ]


def _norm(label: str) -> str:
    return " ".join(label.replace("_", " ").casefold().split())


def modality(o: Obs) -> str:
    return "IMAGE" if o.category.value == "IMAGING" else "DOCUMENT"


def _status(members: list[Obs], window_days: float) -> tuple[str, str | None]:
    if any(o.readability.value != "READABLE" for o in members):
        return "UNDETERMINED", "UNREADABLE_OR_UNCERTAIN"
    dates = [o.observed_at for o in members if o.observed_at]
    if len(dates) > 1 and (max(dates) - min(dates)).days > window_days:
        return "UNDETERMINED", "OUTSIDE_TIME_WINDOW"
    assertions = {o.assertion.value for o in members}
    if {"PRESENT", "ABSENT"} <= assertions:
        return "DISAGREE", "ASSERTION"
    values = [o.quantity for o in members if o.quantity]
    if len(values) > 1:
        units = {q.ucum_unit or q.unit for q in values}
        if len(units) > 1:
            return "UNDETERMINED", "DIFFERENT_UNITS"
        if len({q.value for q in values}) > 1:
            same_day = len(dates) == len(members) and len({d.date() for d in dates}) == 1
            return ("DISAGREE", "VALUE") if same_day else ("UNDETERMINED", "VALUES_DIFFER")
    texts = {_norm(o.text_value) for o in members if o.text_value}
    if len(texts) > 1:
        same_day = len(dates) == len(members) and len({d.date() for d in dates}) == 1
        return ("DISAGREE", "VALUE") if same_day else ("UNDETERMINED", "VALUES_DIFFER")
    if assertions == {"PRESENT"} or assertions == {"ABSENT"}:
        return "AGREE", None
    return "UNDETERMINED", "UNASSERTED"


class MultimodalFusionEngine(BaseEngine):
    engine_id = "E16"

    def operations(self) -> dict[str, Operation]:
        return {"link_observations": self._link, "summarize_links": self._summarize}

    def _links(
        self, request: EngineRequest
    ) -> tuple[list[dict[str, Any]], list[tuple[str, str, list[Obs]]], list[Limitation]]:
        observations = records(request, "observations", Obs, required=True)
        window = request.payload.get("window_days", DEFAULT_WINDOW_DAYS)
        if not isinstance(window, int | float) or window < 0:
            raise InputValidationError("payload.window_days must be a non-negative number")
        groups = concept_groups(observations)
        links: list[dict[str, Any]] = []
        for concept, match, members in groups:
            if len(members) < 2:
                continue
            status, reason = _status(members, window)
            links.append(
                {
                    "concept": concept,
                    "match": match,
                    "status": status,
                    "reason": reason,
                    "observation_ids": [str(o.id) for o in members],
                    "modalities": sorted({modality(o) for o in members}),
                    "artifact_ids": sorted(
                        {str(s.artifact_id) for o in members for s in o.source_spans}
                    ),
                }
            )
        limits = [limitation("EXACT_MATCH_ONLY", "Concepts are linked by identical code or label.")]
        if len({modality(o) for o in observations}) < 2:
            limits.append(limitation("SINGLE_MODALITY", "Fewer than two modalities are present."))
        return links, groups, limits

    def _link(self, request: EngineRequest) -> Outcome:
        links, _, limits = self._links(request)
        return Outcome(output={"links": links}, limitations=limits)

    def _summarize(self, request: EngineRequest) -> Outcome:
        links, groups, limits = self._links(request)
        present = {modality(o) for _, _, members in groups for o in members}
        missing = [
            {
                "concept": concept,
                "observation_ids": [str(o.id) for o in members],
                "absent_modalities": sorted({"IMAGE", "DOCUMENT"} - {modality(o) for o in members}),
            }
            for concept, _, members in groups
            if len({modality(o) for o in members}) < 2
        ]
        return Outcome(
            output={
                "agreements": [x for x in links if x["status"] == "AGREE"],
                "disagreements": [x for x in links if x["status"] == "DISAGREE"],
                "undetermined": [x for x in links if x["status"] == "UNDETERMINED"],
                "missing": missing,
                "modalities_present": sorted(present),
            },
            limitations=limits,
        )
