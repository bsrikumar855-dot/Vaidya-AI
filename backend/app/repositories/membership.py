from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, exists, func, select, text, tuple_, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import (
    CaseMember,
    CaseRecord,
    User,
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)

Position = tuple[datetime, UUID]


def lock_workspace_access(db: Session, workspace_id: UUID, *, shared: bool = False) -> None:
    # Keep role checks and protected reads consistent with membership and access changes.
    lock = func.pg_advisory_xact_lock_shared if shared else func.pg_advisory_xact_lock
    db.execute(select(lock(func.hashtextextended(f"workspace-access:{workspace_id}", 0))))


def set_recipient(db: Session, issuer: str, email: str) -> None:
    db.execute(
        text(
            "SELECT set_config('app.invitee_issuer', :issuer, true), "
            "set_config('app.invitee_email', :email, true)"
        ),
        {"issuer": issuer, "email": email},
    )


def get_user(db: Session, user_id: UUID) -> User | None:
    return db.get(User, user_id)


def active_members(
    db: Session, workspace_id: UUID, limit: int, before: Position | None
) -> list[tuple[WorkspaceMember, str]]:
    query = (
        select(WorkspaceMember, func.coalesce(User.display_name, "Workspace member"))
        .join(User, User.id == WorkspaceMember.user_id)
        .where(
            WorkspaceMember.workspace_id == workspace_id,
            WorkspaceMember.status == "ACTIVE",
            User.status == "ACTIVE",
        )
    )
    if before is not None:
        query = query.where(tuple_(WorkspaceMember.created_at, WorkspaceMember.user_id) < before)
    return [
        (member, name)
        for member, name in db.execute(
            query.order_by(WorkspaceMember.created_at.desc(), WorkspaceMember.user_id.desc()).limit(
                limit
            )
        )
    ]


def get_member(db: Session, workspace_id: UUID, user_id: UUID) -> WorkspaceMember | None:
    return db.get(WorkspaceMember, (workspace_id, user_id))


def another_owner(db: Session, workspace_id: UUID, user_id: UUID) -> bool:
    return bool(
        db.scalar(
            select(
                exists().where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.user_id != user_id,
                    WorkspaceMember.status == "ACTIVE",
                    WorkspaceMember.roles.contains(["owner"]),
                    User.id == WorkspaceMember.user_id,
                    User.status == "ACTIVE",
                )
            )
        )
    )


def active_recipient(db: Session, workspace_id: UUID, issuer: str, email: str) -> bool:
    return bool(
        db.scalar(
            select(
                exists().where(
                    WorkspaceMember.workspace_id == workspace_id,
                    WorkspaceMember.status == "ACTIVE",
                    User.id == WorkspaceMember.user_id,
                    User.oidc_issuer == issuer,
                    User.status == "ACTIVE",
                    func.split_part(User.email, "@", 1) == email.split("@")[0],
                    func.lower(func.split_part(User.email, "@", 2)) == email.split("@")[1],
                )
            )
        )
    )


def revoke_member(db: Session, member: WorkspaceMember) -> None:
    affected = select(CaseMember.case_id).where(
        CaseMember.workspace_id == member.workspace_id,
        CaseMember.user_id == member.user_id,
    )
    db.execute(
        update(CaseRecord)
        .where(
            CaseRecord.workspace_id == member.workspace_id,
            CaseRecord.id.in_(affected),
        )
        .values(version=CaseRecord.version + 1)
    )
    db.execute(
        delete(CaseMember).where(
            CaseMember.workspace_id == member.workspace_id,
            CaseMember.user_id == member.user_id,
        )
    )
    member.status = "REMOVED"


def activate_member(db: Session, workspace_id: UUID, user_id: UUID, roles: list[str]) -> bool:
    changed = db.scalar(
        insert(WorkspaceMember)
        .values(
            workspace_id=workspace_id,
            user_id=user_id,
            roles=roles,
            status="ACTIVE",
        )
        .on_conflict_do_update(
            index_elements=[WorkspaceMember.workspace_id, WorkspaceMember.user_id],
            set_={"roles": roles, "status": "ACTIVE", "updated_at": func.now()},
            where=WorkspaceMember.status != "ACTIVE",
        )
        .returning(WorkspaceMember.user_id)
    )
    return changed is not None


def pending_invites(
    db: Session,
    now: datetime,
    limit: int,
    before: Position | None,
    *,
    workspace_id: UUID | None = None,
    recipient: tuple[str, str] | None = None,
) -> list[WorkspaceInvitation]:
    query = select(WorkspaceInvitation).where(
        WorkspaceInvitation.status == "PENDING",
        WorkspaceInvitation.expires_at > now,
    )
    if workspace_id is not None:
        query = query.where(WorkspaceInvitation.workspace_id == workspace_id)
    if recipient is not None:
        issuer, email = recipient
        query = query.join(Workspace, Workspace.id == WorkspaceInvitation.workspace_id).where(
            Workspace.status == "ACTIVE",
            WorkspaceInvitation.issuer == issuer,
            WorkspaceInvitation.email == email,
        )
    if before is not None:
        query = query.where(tuple_(WorkspaceInvitation.created_at, WorkspaceInvitation.id) < before)
    return list(
        db.scalars(
            query.order_by(
                WorkspaceInvitation.created_at.desc(),
                WorkspaceInvitation.id.desc(),
            ).limit(limit)
        )
    )


def get_pending(
    db: Session,
    invitation_id: UUID,
    now: datetime,
    *,
    workspace_id: UUID | None = None,
    recipient: tuple[str, str] | None = None,
    refresh: bool = False,
) -> WorkspaceInvitation | None:
    query = select(WorkspaceInvitation).where(
        WorkspaceInvitation.id == invitation_id,
        WorkspaceInvitation.status == "PENDING",
        WorkspaceInvitation.expires_at > now,
    )
    if workspace_id is not None:
        query = query.where(WorkspaceInvitation.workspace_id == workspace_id)
    if recipient is not None:
        issuer, email = recipient
        query = query.join(Workspace, Workspace.id == WorkspaceInvitation.workspace_id).where(
            Workspace.status == "ACTIVE",
            WorkspaceInvitation.issuer == issuer,
            WorkspaceInvitation.email == email,
        )
    return db.scalar(query.execution_options(populate_existing=refresh))


def previous_invite(
    db: Session, workspace_id: UUID, user_id: UUID, key: str
) -> WorkspaceInvitation | None:
    return db.scalar(
        select(WorkspaceInvitation).where(
            WorkspaceInvitation.workspace_id == workspace_id,
            WorkspaceInvitation.created_by == user_id,
            WorkspaceInvitation.idempotency_key == key,
        )
    )


def pending_for_email(db: Session, workspace_id: UUID, email: str) -> WorkspaceInvitation | None:
    return db.scalar(
        select(WorkspaceInvitation).where(
            WorkspaceInvitation.workspace_id == workspace_id,
            WorkspaceInvitation.email == email,
            WorkspaceInvitation.status == "PENDING",
        )
    )


def save_invite(db: Session, invitation: WorkspaceInvitation) -> None:
    db.add(invitation)
    db.flush()


def expire_invitation_keys(db: Session, workspace_id: UUID, cutoff: datetime) -> None:
    db.execute(
        update(WorkspaceInvitation)
        .where(
            WorkspaceInvitation.workspace_id == workspace_id,
            WorkspaceInvitation.created_at <= cutoff,
            WorkspaceInvitation.idempotency_key.is_not(None),
        )
        .values(idempotency_key=None)
    )
