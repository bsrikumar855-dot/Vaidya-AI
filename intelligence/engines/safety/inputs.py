"""Reading contract objects out of an engine payload, with the ownership check."""

import re
from typing import Any, TypeVar

from pydantic import BaseModel

from intelligence.contracts.engine import InputValidationError
from vaidya_contracts import ContractError, parse
from vaidya_contracts.models import EngineRequest

M = TypeVar("M", bound=BaseModel)


def items(request: EngineRequest, key: str) -> list[Any]:
    value = request.payload.get(key, [])
    if not isinstance(value, list):
        raise InputValidationError(f"payload.{key} must be a list")
    return value


def check_owner(request: EngineRequest, data: Any) -> None:
    """Reject an object naming another workspace or case."""
    if not isinstance(data, dict):
        return
    for field in ("workspace_id", "case_id"):
        if field in data:
            own = getattr(request, field)
            if str(data[field]).lower() != str(own).lower():
                raise InputValidationError(f"payload object belongs to another {field}")


def one(request: EngineRequest, model: type[M], data: Any) -> M:
    if not isinstance(data, dict):
        raise InputValidationError(f"expected a {model.__name__} object")
    check_owner(request, data)
    try:
        return parse(model, data)
    except (ContractError, ValueError) as exc:
        raise InputValidationError(f"invalid {model.__name__} in payload") from exc


def many(request: EngineRequest, key: str, model: type[M]) -> list[M]:
    return [one(request, model, x) for x in items(request, key)]


# Text a generated claim may not contain: instructions, urgency or dosing (presentation rule 6).
ADVICE = re.compile(
    r"\b(you should|we recommend|is recommended that|should (be )?(take|taken|start|started|stop|"
    r"stopped|prescribed|given|administered)|seek (urgent|immediate|emergency)|immediately|urgently)\b"
    r"|^\s*(start|stop|take|give|administer|prescribe|increase|decrease|discontinue)\b"
    r"|\b\d+(\.\d+)?\s?(mg|mcg|g|ml|units|iu)\b.*\b(daily|twice|hourly|weekly|bd|tds|od|bid|tid)\b",
    re.I,
)
