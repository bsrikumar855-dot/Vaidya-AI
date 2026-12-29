from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.api.dependencies import get_db_session, require_csrf_session, require_session
from app.schemas.workspaces import WorkspaceCreate, WorkspacePage, WorkspaceView
from app.services import workspaces
from app.services.identity import AuthenticatedSession

router = APIRouter(prefix="/workspaces", tags=["Workspaces"])

Database = Annotated[Session, Depends(get_db_session)]
Identity = Annotated[AuthenticatedSession, Depends(require_session)]
WriteIdentity = Annotated[AuthenticatedSession, Depends(require_csrf_session)]


@router.get("", operation_id="listWorkspaces")
def list_workspaces(
    db: Database,
    identity: Identity,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    cursor: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
) -> WorkspacePage:
    return workspaces.list_workspaces(db, identity.user_id, identity.cursor_key, limit, cursor)


@router.post("", status_code=201, operation_id="createWorkspace")
def create_workspace(
    body: WorkspaceCreate,
    db: Database,
    identity: WriteIdentity,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> WorkspaceView:
    return workspaces.create_workspace(db, identity.user_id, idempotency_key, body.name)


@router.get("/{workspace_id}", operation_id="getWorkspace")
def get_workspace(
    workspace_id: UUID, response: Response, db: Database, identity: Identity
) -> WorkspaceView:
    workspace, version = workspaces.get_workspace(db, identity.user_id, workspace_id)
    response.headers["ETag"] = f'"{version}"'
    return workspace


@router.patch("/{workspace_id}", operation_id="updateWorkspace")
def update_workspace(
    workspace_id: UUID,
    body: WorkspaceCreate,
    response: Response,
    db: Database,
    identity: WriteIdentity,
    if_match: Annotated[str | None, Header()] = None,
) -> WorkspaceView:
    workspace, version = workspaces.update_workspace(
        db, identity.user_id, workspace_id, if_match, body.name
    )
    response.headers["ETag"] = f'"{version}"'
    return workspace
