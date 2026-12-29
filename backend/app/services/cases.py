from datetime import UTC
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app import __version__
from app.core.exceptions.errors import AppError
from app.core.policies.pagination import decode_cursor, encode_cursor
from app.core.telemetry.logging import correlation_id_var
from app.database.case_records import CaseRecord
from app.repositories import cases as repository
from app.repositories import workspaces as workspace_repository
from app.repositories.audit import record_event
from app.schemas.cases import CaseCreate, CasePage, CaseUpdate
from app.services import workspaces
from app.services.identity import AuthenticatedSession
from vaidya_contracts import parse
from vaidya_contracts.models import ClinicalCase, ErrorCode

EDITORS = frozenset({"owner", "admin", "clinician_reviewer", "researcher"})


def _view(case: CaseRecord) -> ClinicalCase:
    payload: dict[str, Any] = {
        "schema_version": case.schema_version,
        "id": str(case.id),
        "workspace_id": str(case.workspace_id),
        "correlation_id": str(case.correlation_id),
        "created_at": case.created_at.astimezone(UTC).isoformat(),
        "updated_at": case.updated_at.astimezone(UTC).isoformat(),
        "title": case.title,
        "subject_pseudonym": case.subject_pseudonym,
        "data_classification": case.data_classification,
        "status": case.status,
        "version": case.version,
        "provenance": {
            "produced_by": "platform",
            "producer_version": __version__,
            "source_artifact_ids": [],
            "parent_ids": [],
            "notes": None,
        },
    }
    return parse(ClinicalCase, payload)


def _scope(db: Session, user_id: UUID, workspace_id: UUID) -> set[str]:
    workspace, _ = workspaces.get_workspace(db, user_id, workspace_id)
    workspace_repository.scope(db, user_id, workspace_id)
    return set(workspace.my_roles)


def _deny(
    db: Session, user_id: UUID, workspace_id: UUID, case_id: UUID | None, *, missing: bool = False
) -> AppError:
    record_event(
        db,
        action="case.access_denied",
        resource_type="case",
        outcome="DENIED",
        user_id=user_id,
        workspace_id=workspace_id,
        resource_id=case_id,
        reason="not_found" if missing else "role",
    )
    db.commit()
    if missing:
        return AppError(404, ErrorCode.NOT_FOUND, "Case not found.")
    return AppError(403, ErrorCode.FORBIDDEN, "Your role cannot perform this case action.")


def _get(db: Session, user_id: UUID, workspace_id: UUID, case_id: UUID) -> CaseRecord:
    case = repository.get_case(db, workspace_id, case_id)
    if case is None:
        raise _deny(db, user_id, workspace_id, case_id, missing=True)
    return case


def list_cases(
    db: Session,
    identity: AuthenticatedSession,
    workspace_id: UUID,
    limit: int,
    cursor: str | None,
    *,
    include_archived: bool,
) -> CasePage:
    _scope(db, identity.user_id, workspace_id)
    cursor_scope = b"cases:" + workspace_id.bytes + (b":all" if include_archived else b":active")
    records = repository.list_cases(
        db,
        workspace_id,
        limit + 1,
        decode_cursor(identity.cursor_key, cursor_scope, cursor),
        include_archived=include_archived,
    )
    next_cursor = None
    if len(records) > limit:
        last = records[limit - 1]
        next_cursor = encode_cursor(identity.cursor_key, cursor_scope, (last.created_at, last.id))
    return CasePage(items=[_view(case) for case in records[:limit]], next_cursor=next_cursor)


def get_case(db: Session, user_id: UUID, workspace_id: UUID, case_id: UUID) -> ClinicalCase:
    _scope(db, user_id, workspace_id)
    return _view(_get(db, user_id, workspace_id, case_id))


def create_case(
    db: Session, user_id: UUID, workspace_id: UUID, key: str, body: CaseCreate
) -> ClinicalCase:
    if not _scope(db, user_id, workspace_id).intersection(EDITORS):
        raise _deny(db, user_id, workspace_id, None)
    digest = sha256(body.model_dump_json().encode()).hexdigest()
    creation = repository.reserve_creation(db, workspace_id, user_id, key, digest)
    if creation.request_digest != digest:
        raise AppError(
            409, ErrorCode.CONFLICT, "That idempotency key was used for a different case."
        )
    if creation.response is not None:
        return parse(ClinicalCase, creation.response)
    correlation_id = correlation_id_var.get()
    case = repository.create_case(
        db, workspace_id, user_id, UUID(correlation_id) if correlation_id else uuid4(), body
    )
    if case is None:
        raise AppError(
            409, ErrorCode.CONFLICT, "This subject pseudonym is already in use in the workspace."
        )
    record_event(
        db,
        action="case.created",
        resource_type="case",
        outcome="SUCCESS",
        user_id=user_id,
        workspace_id=workspace_id,
        case_id=case.id,
        resource_id=case.id,
    )
    output = _view(case)
    creation.response = output.model_dump(mode="json")
    db.commit()
    return output


def edit_case(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    case_id: UUID,
    if_match: str | None,
    body: CaseUpdate | None = None,
) -> ClinicalCase:
    roles = _scope(db, user_id, workspace_id)
    case = _get(db, user_id, workspace_id, case_id)
    archiving = body is None
    allowed = (
        (
            bool(roles.intersection({"owner", "admin"}))
            or ("researcher" in roles and case.created_by == user_id)
        )
        if archiving
        else bool(roles.intersection(EDITORS))
    )
    if not allowed:
        raise _deny(db, user_id, workspace_id, case_id)
    if if_match is None:
        raise AppError(428, ErrorCode.VALIDATION_FAILED, "Send the case ETag in If-Match.")
    if if_match != f'"{case.version}"':
        raise AppError(412, ErrorCode.CONFLICT, "Case changed. Reload it before retrying.")
    if case.status == "ARCHIVED":
        if archiving:
            return _view(case)
        raise AppError(409, ErrorCode.CONFLICT, "Archived cases cannot be edited.")
    try:
        repository.change_case(
            db, case, title=body.title if body else None, status=body.status if body else "ARCHIVED"
        )
    except StaleDataError as exc:
        raise AppError(412, ErrorCode.CONFLICT, "Case changed. Reload it before retrying.") from exc
    record_event(
        db,
        action="case.archived" if archiving else "case.updated",
        resource_type="case",
        outcome="SUCCESS",
        user_id=user_id,
        workspace_id=workspace_id,
        case_id=case_id,
        resource_id=case_id,
    )
    output = _view(case)
    db.commit()
    return output
