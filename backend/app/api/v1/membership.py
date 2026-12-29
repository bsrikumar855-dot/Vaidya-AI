from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Query, Response

from app.api.v1.workspaces import Database, Identity, WriteIdentity
from app.schemas.membership import (
    InvitationPage,
    MemberInvite,
    MemberPage,
    MemberUpdate,
    MemberView,
)
from app.services import membership

router = APIRouter(tags=["Workspaces"])
PageLimit = Annotated[int, Query(ge=1, le=100)]
Cursor = Annotated[str | None, Query(min_length=1, max_length=256)]


@router.get("/workspaces/{workspace_id}/members", operation_id="listMembers")
def list_members(
    workspace_id: UUID,
    db: Database,
    identity: Identity,
    limit: PageLimit = 25,
    cursor: Cursor = None,
) -> MemberPage:
    return membership.list_members(db, identity, workspace_id, limit, cursor)


@router.post("/workspaces/{workspace_id}/members", operation_id="inviteMember", status_code=201)
def invite_member(
    workspace_id: UUID,
    body: MemberInvite,
    db: Database,
    identity: WriteIdentity,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> MemberView:
    return membership.invite_member(db, identity.user_id, workspace_id, idempotency_key, body)


@router.patch("/workspaces/{workspace_id}/members/{user_id}", operation_id="updateMember")
def update_member(
    workspace_id: UUID, user_id: UUID, body: MemberUpdate, db: Database, identity: WriteIdentity
) -> MemberView:
    result = membership.change_member(db, identity.user_id, workspace_id, user_id, body.roles)
    if result is None:
        raise RuntimeError("Updating a member must return the updated representation.")
    return result


@router.delete(
    "/workspaces/{workspace_id}/members/{user_id}", operation_id="removeMember", status_code=204
)
def remove_member(
    workspace_id: UUID, user_id: UUID, db: Database, identity: WriteIdentity
) -> Response:
    membership.change_member(db, identity.user_id, workspace_id, user_id, None)
    return Response(status_code=204)


@router.get("/auth/invitations", operation_id="listWorkspaceInvitations")
def list_invitations(
    db: Database, identity: Identity, limit: PageLimit = 25, cursor: Cursor = None
) -> InvitationPage:
    return membership.list_invitations(db, identity, limit, cursor)


@router.post(
    "/auth/invitations/{invitation_id}/accept",
    operation_id="acceptWorkspaceInvitation",
    status_code=204,
)
def accept_invitation(invitation_id: UUID, db: Database, identity: WriteIdentity) -> Response:
    membership.accept_invitation(db, identity.user_id, invitation_id)
    return Response(status_code=204)
