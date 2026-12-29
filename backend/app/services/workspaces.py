from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from app.core.exceptions.errors import AppError
from app.core.policies.pagination import decode_cursor, encode_cursor
from app.repositories import workspaces as repository
from app.repositories.audit import record_workspace_event
from app.schemas.workspaces import WorkspacePage, WorkspaceView
from vaidya_contracts.models import ErrorCode


def _view(row: repository.WorkspaceRow) -> WorkspaceView:
    workspace, member = row
    return WorkspaceView.model_validate(
        {
            "id": workspace.id,
            "name": workspace.name,
            "my_roles": member.roles,
            "created_at": workspace.created_at,
        }
    )


def list_workspaces(
    db: Session, user_id: UUID, key: bytes, limit: int, cursor: str | None
) -> WorkspacePage:
    before = decode_cursor(key, b"workspaces", cursor)
    repository.scope(db, user_id)
    rows = repository.list_visible(db, user_id, limit + 1, before)
    items = [_view(row) for row in rows[:limit]]
    next_cursor = None
    if len(rows) > limit:
        last = items[-1]
        next_cursor = encode_cursor(key, b"workspaces", (last.created_at, last.id))
    return WorkspacePage(items=items, next_cursor=next_cursor)


def create_workspace(db: Session, user_id: UUID, key: str, name: str) -> WorkspaceView:
    repository.scope(db, user_id)
    creation = repository.reserve_creation(db, user_id, key, name)
    if creation.name != name:
        raise AppError(
            409, ErrorCode.CONFLICT, "That idempotency key was used for a different workspace name."
        )
    if creation.response is not None:
        return WorkspaceView.model_validate(creation.response)
    workspace = _view(repository.create_workspace(db, user_id, name))
    record_workspace_event(db, user_id, workspace.id, "workspace.created")
    creation.response = workspace.model_dump(mode="json")
    db.commit()
    return workspace


def _authorized(
    db: Session, user_id: UUID, workspace_id: UUID, *, write: bool = False
) -> repository.WorkspaceRow:
    repository.scope(db, user_id)
    row = repository.find_visible(db, user_id, workspace_id)
    if row is not None and (not write or {"owner", "admin"}.intersection(row[1].roles)):
        return row
    record_workspace_event(db, user_id, workspace_id, "workspace.access_denied", denied=True)
    db.commit()
    if row is None:
        raise AppError(404, ErrorCode.NOT_FOUND, "Workspace not found.")
    raise AppError(403, ErrorCode.FORBIDDEN, "Your role cannot rename this workspace.")


def get_workspace(db: Session, user_id: UUID, workspace_id: UUID) -> tuple[WorkspaceView, int]:
    row = _authorized(db, user_id, workspace_id)
    return _view(row), row[0].version


def update_workspace(
    db: Session, user_id: UUID, workspace_id: UUID, if_match: str | None, name: str
) -> tuple[WorkspaceView, int]:
    row = _authorized(db, user_id, workspace_id, write=True)
    workspace = row[0]
    if if_match is None:
        raise AppError(428, ErrorCode.VALIDATION_FAILED, "Send the workspace ETag in If-Match.")
    if if_match != f'"{workspace.version}"':
        raise AppError(412, ErrorCode.CONFLICT, "Workspace changed. Reload it before retrying.")
    repository.scope(db, user_id, workspace_id)
    try:
        repository.rename(db, workspace, name)
    except StaleDataError as exc:
        raise AppError(
            412, ErrorCode.CONFLICT, "Workspace changed. Reload it before retrying."
        ) from exc
    record_workspace_event(db, user_id, workspace_id, "workspace.updated")
    output = _view(row), workspace.version
    db.commit()
    return output
