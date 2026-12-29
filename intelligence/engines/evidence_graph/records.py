"""Validate records passed in a payload, shared by E11, E16, E17 and E21."""

from typing import Any, TypeVar
from uuid import UUID

from pydantic import BaseModel

from intelligence.contracts.engine import InputValidationError
from vaidya_contracts import ContractError, parse
from vaidya_contracts.models import EngineRequest

M = TypeVar("M", bound=BaseModel)


def records(request: EngineRequest, key: str, model: type[M], *, required: bool = False) -> list[M]:
    """Parse payload[key]; refuse duplicates and records of another workspace or case."""
    raw: Any = request.payload.get(key)
    if raw is None and not required:
        return []
    if not isinstance(raw, list) or not all(isinstance(item, dict) for item in raw):
        raise InputValidationError(f"payload.{key} must be a list of objects")
    out: list[M] = []
    seen: set[UUID] = set()
    for item in raw:
        try:
            parsed = parse(model, item)
        except ContractError as exc:
            raise InputValidationError(f"payload.{key}: {exc}") from exc
        # Literature sources and chunks are not owned by a case and have no such fields.
        for field in ("workspace_id", "case_id"):
            if field in model.model_fields and getattr(parsed, field) != getattr(request, field):
                raise InputValidationError(f"payload.{key} holds a record of another {field[:-3]}")
        mode = getattr(parsed, "execution_mode", None)
        if mode is not None and mode.value != "LIVE":
            raise InputValidationError(f"payload.{key} holds a record that is not LIVE")
        ident: UUID = parsed.id  # type: ignore[attr-defined]
        if ident in seen:
            raise InputValidationError(f"payload.{key} holds a duplicate id")
        seen.add(ident)
        out.append(parsed)
    return out
