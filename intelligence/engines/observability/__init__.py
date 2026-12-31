"""E24: execution summaries without clinical content.

Runs of any level may be recorded. They link by correlation_id and, where the contract has them,
workflow_run_id and engine_run_id.
"""

from typing import Any

from intelligence.contracts.base import BaseEngine, Operation, Outcome, unavailable
from intelligence.contracts.engine import InputValidationError
from vaidya_contracts.models import EngineRequest, ErrorCode

FIELDS = ("engine_id", "engine_version", "run_id", "status", "execution_mode", "correlation_id")
# Identity of workflow, agent and model runs. Ids, versions and states only.
LINKS = (
    "id",
    "workflow_id",
    "workflow_version",
    "workflow_run_id",
    "job_id",
    "state",
    "agent_id",
    "agent_version",
    "engine_run_id",
)
# Usage is reported once per level, so totals take one level and never add them together.
LEVELS = ("engine", "agent", "workflow", "model")


def _level(result: dict[str, Any]) -> str:
    for key, level in (("engine_id", "engine"), ("agent_id", "agent"), ("workflow_id", "workflow")):
        if result.get(key):
            return level
    return "model"


def summarize(result: dict[str, Any]) -> dict[str, Any]:
    """Allow-list projection: findings, evidence, output and error messages never pass through."""
    usage = result.get("usage") or {}
    model = result.get("model") or {}
    return {
        **{k: result.get(k) for k in FIELDS + LINKS},
        "level": _level(result),
        "model_id": model.get("model_id"),
        "provider": model.get("provider"),
        "error_codes": [e.get("code") for e in result.get("errors", [])],
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "cost_usd": usage.get("cost_usd", 0),
        "wall_time_ms": usage.get("wall_time_ms", 0),
    }


class ObservabilityEngine(BaseEngine):
    engine_id = "E24"

    def operations(self) -> dict[str, Operation]:
        return {"record_run": self.record_run, "export_trace": self.export_trace}

    def record_run(self, request: EngineRequest) -> Outcome:
        runs = request.payload.get("runs")
        if not isinstance(runs, list) or not all(isinstance(r, dict) for r in runs):
            raise InputValidationError("payload.runs must be a list of engine results")
        if any(r.get("workspace_id") != str(request.workspace_id) for r in runs):
            raise InputValidationError("runs must belong to the request workspace")
        spans = [summarize(r) for r in runs]
        for span in spans:
            self.services.emit("engine_run", span)
        level = next((x for x in LEVELS if any(s["level"] == x for s in spans)), None)
        totals = {
            k: sum(s[k] for s in spans if s["level"] == level)
            for k in ("input_tokens", "output_tokens", "cost_usd", "wall_time_ms")
        }
        return Outcome(output={"spans": spans, "totals": totals}, requires_review=False)

    def export_trace(self, request: EngineRequest) -> Outcome:
        raise unavailable(
            ErrorCode.DEPENDENCY_UNAVAILABLE, "No OpenTelemetry exporter is configured."
        )
