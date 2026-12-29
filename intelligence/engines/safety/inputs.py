"""Reading contract objects out of an engine payload, with the ownership check."""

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
