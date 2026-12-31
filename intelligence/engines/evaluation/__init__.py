"""E23: metrics computed from supplied predictions and truth, and regression comparison."""

from typing import Any
from uuid import uuid4

from intelligence.contracts.base import BaseEngine, Operation, Outcome
from intelligence.contracts.build import dump, record
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.evaluation.metrics import classification_metrics
from vaidya_contracts.models import EngineRequest, EvaluationResult


class EvaluationEngine(BaseEngine):
    engine_id = "E23"

    def operations(self) -> dict[str, Operation]:
        return {"run_evaluation": self.run_evaluation, "compare_runs": self.compare_runs}

    def run_evaluation(self, request: EngineRequest) -> Outcome:
        p = request.payload
        # The stored result says LIVE, so predictions declared otherwise are never accepted.
        mode = p.get("execution_mode")
        if mode != "LIVE":
            raise InputValidationError("only predictions declared from a LIVE run can be stored")
        truth, predicted = p.get("truth"), p.get("predictions")
        if (
            not isinstance(truth, list)
            or not isinstance(predicted, list)
            or not truth
            or len(truth) != len(predicted)
        ):
            raise InputValidationError(
                "truth and predictions must be equal non-empty lists of labels"
            )
        if len(truth) > 20_000 or len({str(x) for x in [*truth, *predicted]}) > 100:
            raise InputValidationError("at most 20000 samples and 100 distinct labels")
        meta = (
            "subject_type",
            "subject_id",
            "subject_version",
            "dataset_id",
            "dataset_version",
            "dataset_kind",
            "code_revision",
        )
        if missing := [k for k in meta if not p.get(k)]:
            raise InputValidationError(f"missing evaluation metadata: {missing}")
        try:
            result = record(
                EvaluationResult,
                request,
                self.engine_id,
                self.version,
                evaluation_run_id=uuid4(),
                sample_count=len(truth),
                metrics=classification_metrics(
                    [str(t) for t in truth], [str(x) for x in predicted]
                ),
                threshold_met=None,
                execution_mode="LIVE",
                limitations=[],
                **{k: p[k] for k in meta},
            )
        except ValueError as exc:
            raise InputValidationError("evaluation metadata is invalid") from exc
        return Outcome(output={"evaluation": dump(result)})

    def compare_runs(self, request: EngineRequest) -> Outcome:
        def values(key: str) -> tuple[str, dict[str, float]]:
            run: Any = request.payload.get(key)
            if not isinstance(run, dict) or "metrics" not in run:
                raise InputValidationError(f"payload.{key} must be an EvaluationResult")
            return f"{run.get('dataset_id')}@{run.get('dataset_version')}", {
                m["name"]: m["value"] for m in run["metrics"]
            }

        base_data, base = values("baseline")
        new_data, new = values("candidate")
        if base_data != new_data:
            raise InputValidationError("runs on different datasets are not comparable")
        deltas = {k: new[k] - base[k] for k in base.keys() & new.keys()}
        return Outcome(output={"deltas": deltas, "only_in_one": sorted(base.keys() ^ new.keys())})
