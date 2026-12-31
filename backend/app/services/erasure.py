from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from app.database.models import utcnow
from app.repositories import artifacts, cases
from app.repositories.audit import record_event
from app.repositories.case_locks import lock_case_change
from app.repositories.membership import lock_workspace_access
from app.services.cases import (
    CASE_ADMINISTRATORS,
    record_access_overrides,
    scope_case_workspace,
)
from vaidya_contracts.models import ErrorCode

BACKUP_NOTICE = "Erased content may remain in backups until those backups expire."


def _not_found() -> AppError:
    return AppError(404, ErrorCode.NOT_FOUND, "Resource not found.")


def _hold_conflict() -> AppError:
    return AppError(409, ErrorCode.CONFLICT, "A legal hold protects this case.")


def read_legal_hold(db: Session, actor: UUID, workspace: UUID, case_id: UUID) -> bool:
    lock_workspace_access(db, workspace, shared=True)
    roles = scope_case_workspace(db, actor, workspace)
    case = cases.get_case(db, workspace, case_id, include_erasure=True)
    if case is None:
        raise _not_found()
    if not roles.intersection(CASE_ADMINISTRATORS):
        raise AppError(403, ErrorCode.FORBIDDEN, "Only owners and admins can read legal holds.")
    active = case.legal_hold
    if record_access_overrides(db, actor, workspace, [case]):
        db.commit()
    return active


def request_case_erasure(db: Session, actor: UUID, workspace: UUID, case_id: UUID) -> None:
    roles = scope_case_workspace(db, actor, workspace)
    if cases.get_case(db, workspace, case_id, include_erasure=True) is None:
        raise _not_found()
    if not roles.intersection(CASE_ADMINISTRATORS):
        raise AppError(403, ErrorCode.FORBIDDEN, "Only owners and admins can erase cases.")

    lock_case_change(db, case_id)
    lock_workspace_access(db, workspace)
    roles = scope_case_workspace(db, actor, workspace)
    case = cases.get_case(db, workspace, case_id, include_erasure=True)
    if case is None:
        raise _not_found()
    if not roles.intersection(CASE_ADMINISTRATORS):
        raise AppError(403, ErrorCode.FORBIDDEN, "Only owners and admins can erase cases.")
    if case.erasure_requested_at is None:
        if case.legal_hold:
            raise _hold_conflict()
        case.erasure_requested_at = utcnow()
        record_access_overrides(db, actor, workspace, [case])
        record_event(
            db,
            action="case.erasure_requested",
            resource_type="case",
            user_id=actor,
            workspace_id=workspace,
            case_id=case_id,
            resource_id=case_id,
            outcome="SUCCESS",
        )
    db.commit()


def set_legal_hold(
    db: Session, actor: UUID, workspace: UUID, case_id: UUID, *, active: bool
) -> None:
    roles = scope_case_workspace(db, actor, workspace)
    if cases.get_case(db, workspace, case_id, include_erasure=True) is None:
        raise _not_found()
    if "owner" not in roles:
        raise AppError(403, ErrorCode.FORBIDDEN, "Only workspace owners can change legal holds.")

    lock_case_change(db, case_id)
    lock_workspace_access(db, workspace)
    roles = scope_case_workspace(db, actor, workspace)
    case = cases.get_case(db, workspace, case_id, include_erasure=True)
    if case is None:
        raise _not_found()
    if "owner" not in roles:
        raise AppError(403, ErrorCode.FORBIDDEN, "Only workspace owners can change legal holds.")
    if case.erased_at is not None:
        raise AppError(409, ErrorCode.CONFLICT, "Erasure of this case has finished.")
    if case.legal_hold != active:
        case.legal_hold = active
        record_access_overrides(db, actor, workspace, [case])
        record_event(
            db,
            action="case.hold_set" if active else "case.hold_released",
            resource_type="case",
            user_id=actor,
            workspace_id=workspace,
            case_id=case_id,
            resource_id=case_id,
            outcome="SUCCESS",
        )
    db.commit()


def request_artifact_erasure(db: Session, actor: UUID, workspace: UUID, artifact_id: UUID) -> None:
    scope_case_workspace(db, actor, workspace)
    initial = artifacts.find(db, workspace, artifact_id, include_erasure=True)
    if initial is None:
        raise _not_found()
    case_id = initial.case_id
    # The first lookup establishes visibility without trusting a caller-supplied parent ID.
    # Refresh after both locks so concurrent role changes and legal holds are observed.
    db.rollback()
    lock_case_change(db, case_id)
    lock_workspace_access(db, workspace)
    roles = scope_case_workspace(db, actor, workspace)
    row = artifacts.find(db, workspace, artifact_id, include_erasure=True)
    case = cases.get_case(db, workspace, case_id, include_erasure=True)
    if row is None or case is None:
        raise _not_found()
    is_manager = bool(roles.intersection(CASE_ADMINISTRATORS))
    if not is_manager and not ("researcher" in roles and row.uploaded_by == actor):
        raise AppError(403, ErrorCode.FORBIDDEN, "Your role cannot erase this artifact.")
    if row.erasure_requested_at is None and case.erasure_requested_at is None:
        if case.legal_hold:
            raise _hold_conflict()
        row.erasure_requested_at = utcnow()
        if is_manager:
            record_access_overrides(db, actor, workspace, [case])
        record_event(
            db,
            action="artifact.erasure_requested",
            resource_type="artifact",
            user_id=actor,
            workspace_id=workspace,
            case_id=case_id,
            resource_id=artifact_id,
            outcome="SUCCESS",
        )
    db.commit()
