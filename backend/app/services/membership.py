from datetime import timedelta
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from app.core.policies.pagination import decode_cursor, encode_cursor
from app.database import WorkspaceInvitation, WorkspaceMember
from app.database.models import utcnow
from app.repositories import membership as repository
from app.repositories import workspaces as workspace_repository
from app.repositories.audit import record_event
from app.repositories.idempotency import lock_creation
from app.schemas.membership import (
    InvitationPage,
    InvitationView,
    MemberInvite,
    MemberPage,
    MemberView,
    normalize_email,
)
from app.schemas.workspaces import Role, WorkspaceView
from app.services import workspaces
from app.services.identity import AuthenticatedSession
from vaidya_contracts.models import ErrorCode

MANAGERS = frozenset({"owner", "admin"})
MEMBER_READERS = MANAGERS | {"clinician_reviewer", "researcher"}


def _event(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    action: str,
    resource_id: UUID | None = None,
    *,
    denied: bool = False,
) -> None:
    record_event(
        db,
        action=f"workspace.{action}",
        resource_type="workspace_member",
        outcome="DENIED" if denied else "SUCCESS",
        user_id=user_id,
        workspace_id=workspace_id,
        resource_id=resource_id,
    )


def _deny(db: Session, user_id: UUID, workspace_id: UUID) -> AppError:
    _event(db, user_id, workspace_id, "member_access_denied", denied=True)
    db.commit()
    return AppError(403, ErrorCode.FORBIDDEN, "Your role cannot perform this membership action.")


def _scope(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    *,
    managing: bool,
) -> WorkspaceView:
    repository.lock_workspace_access(db, workspace_id, shared=not managing)
    workspace, _ = workspaces.get_workspace(db, user_id, workspace_id)
    workspace_repository.scope(db, user_id, workspace_id)
    if not (MANAGERS if managing else MEMBER_READERS).intersection(workspace.my_roles):
        raise _deny(db, user_id, workspace_id)
    return workspace


def _invite_member_view(invitation: WorkspaceInvitation, *, replay: bool = False) -> MemberView:
    return MemberView.model_validate(
        {
            "user_id": invitation.id,
            "display_name": invitation.email,
            "status": "INVITED",
            "roles": invitation.initial_roles if replay else invitation.roles,
        }
    )


def list_members(
    db: Session,
    identity: AuthenticatedSession,
    workspace_id: UUID,
    limit: int,
    cursor: str | None,
) -> MemberPage:
    workspace = _scope(db, identity.user_id, workspace_id, managing=False)
    include_invites = bool(MANAGERS.intersection(workspace.my_roles))
    scope = b"members:" + workspace_id.bytes + (b":all" if include_invites else b":active")
    before = decode_cursor(identity.cursor_key, scope, cursor)
    active = repository.active_members(db, workspace_id, limit + 1, before)
    items = [
        (
            (member.created_at, member.user_id),
            MemberView.model_validate(
                {
                    "user_id": member.user_id,
                    "display_name": name,
                    "roles": member.roles,
                    "status": "ACTIVE",
                }
            ),
        )
        for member, name in active
    ]
    if include_invites:
        items.extend(
            ((invite.created_at, invite.id), _invite_member_view(invite))
            for invite in repository.pending_invites(
                db, utcnow(), limit + 1, before, workspace_id=workspace_id
            )
        )
    items.sort(key=lambda item: item[0], reverse=True)
    next_cursor = (
        encode_cursor(identity.cursor_key, scope, items[limit - 1][0])
        if len(items) > limit
        else None
    )
    return MemberPage(items=[item for _, item in items[:limit]], next_cursor=next_cursor)


def invite_member(
    db: Session,
    user_id: UUID,
    workspace_id: UUID,
    key: str,
    body: MemberInvite,
) -> MemberView:
    lock_creation(db, f"workspace-invite:{workspace_id}:{user_id}", key)
    workspace = _scope(db, user_id, workspace_id, managing=True)
    if "owner" in body.roles and "owner" not in workspace.my_roles:
        raise _deny(db, user_id, workspace_id)
    now = utcnow()
    repository.expire_invitation_keys(db, workspace_id, now - timedelta(hours=24))
    previous = repository.previous_invite(db, workspace_id, user_id, key)
    if previous is not None:
        if previous.email != body.email or previous.initial_roles != body.roles:
            raise AppError(409, ErrorCode.CONFLICT, "This key was used for a different invitation.")
        return _invite_member_view(previous, replay=True)
    user = repository.get_user(db, user_id)
    if user is None or user.status != "ACTIVE":
        raise AppError(401, ErrorCode.UNAUTHENTICATED, "Sign in to continue.")
    if repository.active_recipient(db, workspace_id, user.oidc_issuer, body.email):
        raise AppError(409, ErrorCode.CONFLICT, "This email already has an active membership.")
    pending = repository.pending_for_email(db, workspace_id, body.email)
    if pending is not None:
        if pending.expires_at > now:
            raise AppError(
                409, ErrorCode.CONFLICT, "A pending invitation already exists for this email."
            )
        pending.status = "REVOKED"
        db.flush()
    invitation = WorkspaceInvitation(
        id=uuid4(),
        workspace_id=workspace_id,
        workspace_name=workspace.name,
        created_by=user_id,
        issuer=user.oidc_issuer,
        email=body.email,
        roles=list(body.roles),
        initial_roles=list(body.roles),
        status="PENDING",
        idempotency_key=key,
        created_at=now,
        expires_at=now + timedelta(days=7),
    )
    repository.save_invite(db, invitation)
    _event(db, user_id, workspace_id, "member_invited", invitation.id)
    result = _invite_member_view(invitation)
    db.commit()
    return result


def change_member(
    db: Session,
    actor_id: UUID,
    workspace_id: UUID,
    member_id: UUID,
    roles: list[Role] | None,
) -> MemberView | None:
    workspace = _scope(db, actor_id, workspace_id, managing=True)
    member = repository.get_member(db, workspace_id, member_id)
    target: WorkspaceMember | WorkspaceInvitation
    if member is not None and member.status == "ACTIVE":
        target = member
    else:
        invitation = repository.get_pending(db, member_id, utcnow(), workspace_id=workspace_id)
        if invitation is None:
            _event(db, actor_id, workspace_id, "member_access_denied", denied=True)
            db.commit()
            raise AppError(404, ErrorCode.NOT_FOUND, "Member or invitation not found.")
        target = invitation
    if "owner" not in workspace.my_roles and ("owner" in target.roles or "owner" in (roles or ())):
        raise _deny(db, actor_id, workspace_id)
    if isinstance(target, WorkspaceInvitation):
        if roles is None:
            target.status = "REVOKED"
            output = None
        else:
            target.roles = list(roles)
            output = _invite_member_view(target)
    else:
        if (
            "owner" in target.roles
            and "owner" not in (roles or ())
            and not repository.another_owner(db, workspace_id, member_id)
        ):
            _event(db, actor_id, workspace_id, "member_access_denied", denied=True)
            db.commit()
            raise AppError(409, ErrorCode.CONFLICT, "The workspace must have an active owner.")
        if roles is None:
            repository.revoke_member(db, target)
            output = None
        else:
            target.roles = list(roles)
            user = repository.get_user(db, target.user_id)
            output = MemberView(
                user_id=target.user_id,
                display_name=(user.display_name if user else None) or "Workspace member",
                roles=roles,
                status="ACTIVE",
            )
    _event(
        db,
        actor_id,
        workspace_id,
        "member_removed" if roles is None else "member_roles_changed",
        member_id,
    )
    db.commit()
    return output


def _recipient(db: Session, user_id: UUID) -> tuple[str, str] | None:
    user = repository.get_user(db, user_id)
    if user is None or user.status != "ACTIVE" or not user.email:
        return None
    try:
        email = normalize_email(user.email)
    except ValueError:
        return None
    repository.set_recipient(db, user.oidc_issuer, email)
    return user.oidc_issuer, email


def list_invitations(
    db: Session,
    identity: AuthenticatedSession,
    limit: int,
    cursor: str | None,
) -> InvitationPage:
    recipient = _recipient(db, identity.user_id)
    if recipient is None:
        return InvitationPage(items=[], next_cursor=None)
    scope = b"invitations"
    before = decode_cursor(identity.cursor_key, scope, cursor)
    rows = repository.pending_invites(db, utcnow(), limit + 1, before, recipient=recipient)
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(identity.cursor_key, scope, (last.created_at, last.id))
    return InvitationPage(
        items=[
            InvitationView.model_validate(
                {"id": row.id, "workspace_name": row.workspace_name, "roles": row.roles}
            )
            for row in rows[:limit]
        ],
        next_cursor=next_cursor,
    )


def accept_invitation(db: Session, user_id: UUID, invitation_id: UUID) -> None:
    recipient = _recipient(db, user_id)
    invitation = (
        repository.get_pending(db, invitation_id, utcnow(), recipient=recipient)
        if recipient
        else None
    )
    if invitation is not None and recipient is not None:
        workspace_id = invitation.workspace_id
        repository.lock_workspace_access(db, workspace_id)
        workspace_repository.scope(db, user_id, workspace_id)
        invitation = repository.get_pending(
            db,
            invitation_id,
            utcnow(),
            workspace_id=workspace_id,
            recipient=recipient,
            refresh=True,
        )
        if invitation is not None:
            activated = repository.activate_member(db, workspace_id, user_id, invitation.roles)
            invitation.status = "ACCEPTED"
            _event(db, user_id, workspace_id, "invitation_accepted", invitation_id)
            db.commit()
            if not activated:
                raise AppError(409, ErrorCode.CONFLICT, "You already belong to this workspace.")
            return
    record_event(
        db,
        action="workspace.invitation_access_denied",
        resource_type="workspace_member",
        outcome="DENIED",
        user_id=user_id,
        resource_id=invitation_id,
    )
    db.commit()
    raise AppError(404, ErrorCode.NOT_FOUND, "Invitation not found or no longer available.")
