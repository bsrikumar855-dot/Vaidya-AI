"""Helpers for building contract objects that belong to a request."""

import hashlib
from datetime import UTC, datetime
from typing import Any, TypeVar
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from pydantic import BaseModel

from vaidya_contracts import CONTRACT_VERSION, parse
from vaidya_contracts.models import EngineError, ErrorCode, Limitation, Provenance

M = TypeVar("M", bound=BaseModel)


def now() -> datetime:
    return datetime.now(UTC)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def stable_id(*parts: object) -> UUID:
    """Same inputs give the same id, so reprocessing does not duplicate records."""
    return uuid5(NAMESPACE_URL, "vaidya:" + "|".join(str(p) for p in parts))


def limitation(code: str, message: str) -> Limitation:
    return Limitation(code=code, message=message)


def error(
    code: ErrorCode,
    message: str,
    component: str,
    *,
    retryable: bool = False,
    **details: str | int | float | bool | None,
) -> EngineError:
    return EngineError(
        code=code,
        message=message,
        retryable=retryable,
        component=component,
        details=details,
        occurred_at=now(),
    )


def provenance(
    produced_by: str,
    version: str,
    *,
    artifacts: list[UUID] | None = None,
    parents: list[UUID] | None = None,
    notes: str | None = None,
) -> Provenance:
    return Provenance(
        produced_by=produced_by,
        producer_version=version,
        source_artifact_ids=list(artifacts or []),
        parent_ids=list(parents or []),
        notes=notes,
    )


def record(
    model: type[M],
    request: Any,  # anything carrying the ownership fields
    produced_by: str,
    version: str,
    /,
    *,
    id: UUID | None = None,
    artifacts: list[UUID] | None = None,
    parents: list[UUID] | None = None,
    **fields: Any,
) -> M:
    """Build and schema-validate a record carrying the request's ownership fields.

    Only the common fields the contract declares are filled in.
    """
    base: dict[str, Any] = {
        "schema_version": CONTRACT_VERSION,
        "id": id or uuid4(),
        "workspace_id": request.workspace_id,
        "case_id": request.case_id,
        "correlation_id": request.correlation_id,
        "execution_id": getattr(request, "execution_id", None),
        "created_at": now(),
        "provenance": provenance(
            produced_by,
            version,
            artifacts=request.artifact_ids if artifacts is None else artifacts,
            parents=[request.id] if parents is None else parents,
        ),
    }
    data = {k: v for k, v in base.items() if k in model.model_fields} | fields
    return parse(model, model.model_validate(data).model_dump(mode="json"))


def dump(obj: BaseModel) -> dict[str, Any]:
    return obj.model_dump(mode="json")
