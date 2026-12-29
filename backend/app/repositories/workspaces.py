from datetime import datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import Select, Table, select, text, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from app.database import Workspace, WorkspaceMember, set_tenant_context
from app.database.models import utcnow
from app.database.workspace_records import WorkspaceCreation
from app.repositories.idempotency import lock_creation
from vaidya_contracts.models import ErrorCode

WorkspaceRow = tuple[Workspace, WorkspaceMember]


def scope(db: Session, user_id: UUID, workspace_id: UUID | None = None) -> None:
    if not db.scalar(text("SELECT row_security_active('workspaces')")):
        raise AppError(503, ErrorCode.DEPENDENCY_UNAVAILABLE, "Workspace isolation is unavailable.")
    set_tenant_context(db.connection(), user_id=user_id, workspace_id=workspace_id)


def _visible(user_id: UUID) -> Select[Workspace, WorkspaceMember]:
    return (
        select(Workspace, WorkspaceMember)
        .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
        .where(
            WorkspaceMember.user_id == user_id,
            WorkspaceMember.status == "ACTIVE",
            Workspace.status == "ACTIVE",
        )
    )


def list_visible(
    db: Session, user_id: UUID, limit: int, before: tuple[datetime, UUID] | None
) -> list[WorkspaceRow]:
    query = _visible(user_id).order_by(Workspace.created_at.desc(), Workspace.id.desc())
    if before is not None:
        query = query.where(tuple_(Workspace.created_at, Workspace.id) < before)
    return [(workspace, member) for workspace, member in db.execute(query.limit(limit))]


def find_visible(db: Session, user_id: UUID, workspace_id: UUID) -> WorkspaceRow | None:
    row = db.execute(_visible(user_id).where(Workspace.id == workspace_id)).one_or_none()
    return (row[0], row[1]) if row is not None else None


def reserve_creation(db: Session, user_id: UUID, key: str, name: str) -> WorkspaceCreation:
    lock_creation(db, f"workspace-create:{user_id}", key)
    now = utcnow()
    values = {"name": name, "expires_at": now + timedelta(hours=24), "response": None}
    db.execute(
        insert(WorkspaceCreation)
        .values(user_id=user_id, key=key, **values)
        .on_conflict_do_update(
            index_elements=[WorkspaceCreation.user_id, WorkspaceCreation.key],
            set_=values,
            where=WorkspaceCreation.expires_at <= now,
        )
    )
    return db.execute(
        select(WorkspaceCreation).where(
            WorkspaceCreation.user_id == user_id,
            WorkspaceCreation.key == key,
        )
    ).scalar_one()


def create_workspace(db: Session, user_id: UUID, name: str) -> WorkspaceRow:
    workspace_id = uuid4()
    scope(db, user_id, workspace_id)
    # Query visibility starts when the initial membership exists, so omit INSERT RETURNING.
    db.execute(
        insert(cast(Table, Workspace.__table__))
        .inline()
        .values(id=workspace_id, name=name, created_by=user_id)
    )
    db.add(
        WorkspaceMember(
            workspace_id=workspace_id, user_id=user_id, roles=["owner"], status="ACTIVE"
        )
    )
    db.flush()
    workspace, member = db.execute(_visible(user_id).where(Workspace.id == workspace_id)).one()
    return workspace, member


def rename(db: Session, workspace: Workspace, name: str) -> None:
    workspace.name = name
    workspace.version += 1
    db.flush()
