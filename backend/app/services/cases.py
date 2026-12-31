from datetime import UTC
from hashlib import sha256
from typing import Any, Literal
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
from app.repositories.idempotency import lock_creation
from app.repositories.membership import lock_workspace_access
from app.schemas.cases import CaseAccess, CaseCreate, CasePage, CaseUpdate
from app.services import workspaces
from app.services.identity import AuthenticatedSession
from vaidya_contracts import parse
from vaidya_contracts.models import ClinicalCase, ErrorCode

EDITORS = frozenset({"owner", "admin", "clinician_reviewer", "researcher"})
CASE_ADMINISTRATORS = frozenset({"owner", "admin"})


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


def scope_case_workspace(db: Session, user_id: UUID, workspace_id: UUID) -> set[str]:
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


def require_visible_case(
    db: Session, user_id: UUID, workspace_id: UUID, case_id: UUID
) -> CaseRecord:
    case = repository.get_case(db, workspace_id, case_id)
    if case is None:
        raise _deny(db, user_id, workspace_id, case_id, missing=True)
    return case


def record_access_overrides(
    db: Session, user_id: UUID, workspace_id: UUID, cases: list[CaseRecord]
) -> bool:
    restricted = [case.id for case in cases if case.restricted]
    if not restricted:
        return False
    assigned = repository.assigned_cases(db, workspace_id, user_id, restricted)
    overrides = [case_id for case_id in restricted if case_id not in assigned]
    for case_id in overrides:
        record_event(
            db,
            action="case.access_override",
            resource_type="case",
            outcome="SUCCESS",
            user_id=user_id,
            workspace_id=workspace_id,
            case_id=case_id,
            resource_id=case_id,
        )
    return bool(overrides)


def _can_manage_case(roles: set[str], case: CaseRecord, user_id: UUID) -> bool:
    return bool(CASE_ADMINISTRATORS.intersection(roles)) or (
        "researcher" in roles and case.created_by == user_id
    )


def _check_version(case: CaseRecord, if_match: str | None) -> None:
    if if_match is None:
        raise AppError(428, ErrorCode.VALIDATION_FAILED, "Send the case ETag in If-Match.")
    if if_match != f'"{case.version}"':
        raise AppError(412, ErrorCode.CONFLICT, "Case changed. Reload it before retrying.")


def list_cases(
    db: Session,
    identity: AuthenticatedSession,
    workspace_id: UUID,
    limit: int,
    cursor: str | None,
    *,
    include_archived: bool,
    search: str | None = None,
    status: str | None = None,
) -> CasePage:
    lock_workspace_access(db, workspace_id, shared=True)
    roles = scope_case_workspace(db, identity.user_id, workspace_id)
    cursor_scope = b"cases:" + workspace_id.bytes + (b":all" if include_archived else b":active")
    search = search.strip() if search else None
    if status:
        cursor_scope += b":status:" + status.encode()
    if search:
        cursor_scope += b":q:" + search.encode()
    records = repository.list_cases(
        db,
        workspace_id,
        limit + 1,
        decode_cursor(identity.cursor_key, cursor_scope, cursor),
        include_archived=include_archived,
        search=search,
        status=status,
    )
    next_cursor = None
    if len(records) > limit:
        last = records[limit - 1]
        next_cursor = encode_cursor(identity.cursor_key, cursor_scope, (last.created_at, last.id))
    visible = records[:limit]
    result = CasePage(items=[_view(case) for case in visible], next_cursor=next_cursor)
    if CASE_ADMINISTRATORS.intersection(roles) and record_access_overrides(
        db, identity.user_id, workspace_id, visible
    ):
        db.commit()
    return result


def get_case(db: Session, user_id: UUID, workspace_id: UUID, case_id: UUID) -> ClinicalCase:
    lock_workspace_access(db, workspace_id, shared=True)
    roles = scope_case_workspace(db, user_id, workspace_id)
    case = require_visible_case(db, user_id, workspace_id, case_id)
    result = _view(case)
    if CASE_ADMINISTRATORS.intersection(roles) and record_access_overrides(
        db, user_id, workspace_id, [case]
    ):
        db.commit()
    return result


def create_case(
    db: Session, user_id: UUID, workspace_id: UUID, key: str, body: CaseCreate
) -> ClinicalCase:
    lock_creation(db, f"case-create:{workspace_id}:{user_id}", key)
    lock_workspace_access(db, workspace_id)
    roles = scope_case_workspace(db, user_id, workspace_id)
    if not roles.intersection(EDITORS):
        raise _deny(db, user_id, workspace_id, None)
    digest = sha256(body.model_dump_json().encode()).hexdigest()
    creation = repository.reserve_creation(db, workspace_id, user_id, key, digest)
    saved = repository.creation_response(db, creation) if creation.has_response else None
    if creation.has_response and saved is None:
        raise _deny(db, user_id, workspace_id, None, missing=True)
    if creation.request_digest != digest:
        raise AppError(
            409, ErrorCode.CONFLICT, "That idempotency key was used for a different case."
        )
    if saved is not None:
        replay = parse(ClinicalCase, saved)
        replayed_case = require_visible_case(db, user_id, workspace_id, replay.id)
        if CASE_ADMINISTRATORS.intersection(roles) and record_access_overrides(
            db, user_id, workspace_id, [replayed_case]
        ):
            db.commit()
        return replay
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
    repository.save_creation_response(db, creation, case.id, output.model_dump(mode="json"))
    db.commit()
    return output


def edit_case(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    case_id: UUID,
    if_match: str | None,
    change: CaseUpdate | Literal["archive", "restore"],
) -> ClinicalCase:
    lock_workspace_access(db, workspace_id)
    roles = scope_case_workspace(db, user_id, workspace_id)
    case = require_visible_case(db, user_id, workspace_id, case_id)
    body = change if isinstance(change, CaseUpdate) else None
    allowed = bool(roles.intersection(EDITORS)) if body else _can_manage_case(roles, case, user_id)
    if not allowed:
        raise _deny(db, user_id, workspace_id, case_id)
    _check_version(case, if_match)
    override = bool(CASE_ADMINISTRATORS.intersection(roles)) and record_access_overrides(
        db, user_id, workspace_id, [case]
    )
    if case.status == "ARCHIVED":
        if change == "archive":
            result = _view(case)
            if override:
                db.commit()
            return result
        if body:
            raise AppError(409, ErrorCode.CONFLICT, "Archived cases cannot be edited.")
    elif change == "restore":
        raise AppError(409, ErrorCode.CONFLICT, "Only archived cases can be restored.")
    status = body.status if body else "ARCHIVED" if change == "archive" else "OPEN"
    action = "case.updated" if body else "case.archived" if change == "archive" else "case.restored"
    try:
        repository.change_case(db, case, title=body.title if body else None, status=status)
    except StaleDataError as exc:
        raise AppError(412, ErrorCode.CONFLICT, "Case changed. Reload it before retrying.") from exc
    record_event(
        db,
        action=action,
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


def read_case_access(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    case_id: UUID,
) -> tuple[CaseAccess, int]:
    lock_workspace_access(db, workspace_id, shared=True)
    roles = scope_case_workspace(db, user_id, workspace_id)
    case = require_visible_case(db, user_id, workspace_id, case_id)
    if not _can_manage_case(roles, case, user_id):
        raise _deny(db, user_id, workspace_id, case_id)
    result = CaseAccess(
        restricted=case.restricted, user_ids=repository.access_members(db, workspace_id, case_id)
    )
    version = case.version
    if CASE_ADMINISTRATORS.intersection(roles) and record_access_overrides(
        db, user_id, workspace_id, [case]
    ):
        db.commit()
    return result, version


def change_case_access(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    case_id: UUID,
    if_match: str | None,
    body: CaseAccess,
) -> tuple[CaseAccess, int]:
    lock_workspace_access(db, workspace_id)
    roles = scope_case_workspace(db, user_id, workspace_id)
    case = require_visible_case(db, user_id, workspace_id, case_id)
    if not _can_manage_case(roles, case, user_id):
        raise _deny(db, user_id, workspace_id, case_id)
    _check_version(case, if_match)
    if body.user_ids and set(body.user_ids) != repository.active_users(
        db, workspace_id, body.user_ids
    ):
        raise AppError(422, ErrorCode.VALIDATION_FAILED, "Select active members of this workspace.")
    if (
        body.restricted
        and not CASE_ADMINISTRATORS.intersection(roles)
        and user_id not in body.user_ids
    ):
        raise AppError(
            422, ErrorCode.VALIDATION_FAILED, "Keep your own access when restricting this case."
        )
    if CASE_ADMINISTRATORS.intersection(roles):
        record_access_overrides(db, user_id, workspace_id, [case])
    repository.replace_access(db, case, body.restricted, body.user_ids)
    version = case.version
    record_event(
        db,
        action="case.access_changed",
        resource_type="case",
        outcome="SUCCESS",
        user_id=user_id,
        workspace_id=workspace_id,
        case_id=case_id,
        resource_id=case_id,
    )
    db.commit()
    return CaseAccess(restricted=body.restricted, user_ids=sorted(body.user_ids)), version
