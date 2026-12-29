"""E17: order observations by observation time and subtract only comparable measurements."""

from decimal import Decimal
from itertools import pairwise
from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import limitation
from intelligence.engines.evidence_graph.records import records
from intelligence.engines.multimodal_fusion.engine import concept_groups
from vaidya_contracts.models import ClinicalObservation, EngineRequest

Obs = ClinicalObservation


def _point(o: Obs) -> dict[str, Any]:
    q = o.quantity
    return {
        "observation_id": str(o.id),
        "observed_at": o.observed_at.isoformat() if o.observed_at else None,
        "category": o.category.value,
        "label": o.label,
        "assertion": o.assertion.value,
        "value": q.value if q else None,
        "unit": q.unit if q else None,
        "ucum_unit": q.ucum_unit if q else None,
        "reference_low": q.reference_low if q else None,
        "reference_high": q.reference_high if q else None,
        "readability": o.readability.value,
        "artifact_ids": sorted({str(s.artifact_id) for s in o.source_spans}),
    }


def _incomparable(a: Obs, b: Obs) -> str | None:
    if a.quantity is None or b.quantity is None:
        return "NO_QUANTITY"
    if "UNCERTAIN" in (a.readability.value, b.readability.value):
        return "UNCERTAIN_READING"
    if a.assertion.value != "PRESENT" or b.assertion.value != "PRESENT":
        return "NOT_A_PRESENT_MEASUREMENT"
    if not a.quantity.ucum_unit or not b.quantity.ucum_unit:
        return "UNIT_NOT_NORMALIZED"
    if a.quantity.ucum_unit != b.quantity.ucum_unit:
        return "DIFFERENT_UNITS"
    if a.category != b.category:
        return "DIFFERENT_CATEGORY"
    if a.observed_at == b.observed_at:
        return "SAME_TIME"
    return None


def _change(a: Obs, b: Obs) -> dict[str, Any]:
    assert a.observed_at and b.observed_at  # noqa: S101 - only dated points are passed
    reason = _incomparable(a, b)
    out: dict[str, Any] = {
        "from_id": str(a.id),
        "to_id": str(b.id),
        "days": (b.observed_at - a.observed_at).total_seconds() / 86400,
        "comparable": reason is None,
        "reason": reason,
        "absolute_change": None,
        "relative_change": None,
        "reference_range_differs": None,
    }
    qa, qb = a.quantity, b.quantity
    if reason is None and qa and qb:
        before, after = Decimal(str(qa.value)), Decimal(str(qb.value))
        out["absolute_change"] = float(after - before)
        if before:
            out["relative_change"] = float((after - before) / abs(before))
        out["reference_range_differs"] = (qa.reference_low, qa.reference_high) != (
            qb.reference_low,
            qb.reference_high,
        )
    return out


class LongitudinalEngine(BaseEngine):
    engine_id = "E17"

    def operations(self) -> dict[str, Operation]:
        return {"build_timeline": self._timeline, "compare_series": self._compare}

    def _timeline(self, request: EngineRequest) -> Outcome:
        observations = records(request, "observations", Obs, required=True)
        dated = sorted(
            (o for o in observations if o.observed_at), key=lambda o: (o.observed_at, str(o.id))
        )
        return Outcome(
            output={
                "timeline": [_point(o) for o in dated],
                "undated": [_point(o) for o in observations if not o.observed_at],
            },
            requires_review=False,
        )

    def _compare(self, request: EngineRequest) -> Outcome:
        series = []
        for concept, match, members in concept_groups(
            records(request, "observations", Obs, required=True)
        ):
            dated = sorted(
                (o for o in members if o.observed_at), key=lambda o: (o.observed_at, str(o.id))
            )
            if len(members) < 2:
                continue
            series.append(
                {
                    "concept": concept,
                    "match": match,
                    "points": [_point(o) for o in dated],
                    "undated": [_point(o) for o in members if not o.observed_at],
                    "changes": [_change(a, b) for a, b in pairwise(dated)],
                }
            )
        return Outcome(
            output={"series": series},
            limitations=[
                limitation(
                    "NOT_CLINICAL_SIGNIFICANCE", "A change is arithmetic, not an assessment."
                ),
                limitation("METHOD_NOT_COMPARED", "Measurement method is not recorded or checked."),
            ],
        )
