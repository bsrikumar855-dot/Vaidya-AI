from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import UUID

import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.database import (
    AuditEvent,
    CaseRecord,
    User,
    WorkspaceInvitation,
    WorkspaceMember,
    set_tenant_context,
)
from app.database.case_records import CaseCreationResponse
from app.database.models import utcnow
from backend.tests.test_migrations import alembic_config
from backend.tests.test_workspaces import client_as as client_as
from backend.tests.test_workspaces import empty as empty
from backend.tests.test_workspaces import engine as engine
from backend.tests.test_workspaces import pytestmark as pytestmark
from backend.tests.test_workspaces import tenants as tenants

INVITES = "/api/v1/auth/invitations"
MEMBER_KEY = {"Idempotency-Key": "test-workspace-invite"}
CASE_KEY = {"Idempotency-Key": "test-restricted-case"}
EMAIL = "researcher@example.test"


def _path(workspace: UUID, suffix: str) -> str:
    return f"/api/v1/workspaces/{workspace}/{suffix}"


def _invite(api: TestClient, workspace: UUID, roles: list[str], *, email: str = EMAIL) -> str:
    response = api.post(
        _path(workspace, "members"), headers=MEMBER_KEY, json={"email": email, "roles": roles}
    )
    assert response.status_code == 201, response.text
    return str(response.json()["user_id"])


def _add_member(engine: Engine, workspace: UUID, user: UUID, role: str) -> None:
    with Session(engine) as db, db.begin():
        db.add(WorkspaceMember(workspace_id=workspace, user_id=user, roles=[role], status="ACTIVE"))


def test_invitations_bind_verified_email_and_provider(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    owner = client_as(tenants["user_a"])
    recipient = client_as(tenants["user_b"])
    workspace_id = tenants["ws_a"]
    invite_id = _invite(owner, workspace_id, ["viewer"], email="researcher@Example.TEST")
    root = _path(workspace_id, "members")
    assert _invite(owner, workspace_id, ["viewer"]) == invite_id
    assert (
        owner.post(
            root, headers=MEMBER_KEY, json={"email": EMAIL, "roles": ["researcher"]}
        ).status_code
        == 409
    )
    assert (
        owner.post(
            root,
            headers={"Idempotency-Key": "another-invite"},
            json={"email": EMAIL, "roles": ["viewer"]},
        ).status_code
        == 409
    )
    assert owner.get(root).json()["items"][0]["status"] == "INVITED"
    assert client_as(None).get(INVITES).status_code == 401
    assert recipient.get(INVITES).json()["items"] == []
    assert recipient.post(f"{INVITES}/{invite_id}/accept").status_code == 404
    with Session(engine) as db, db.begin():
        user = db.get(User, tenants["user_b"])
        assert user is not None
        original_issuer = user.oidc_issuer
        user.email = EMAIL
        user.oidc_issuer = "https://different.example.test"
    assert recipient.get(INVITES).json()["items"] == []
    with Session(engine) as db, db.begin():
        user = db.get(User, tenants["user_b"])
        assert user is not None
        user.oidc_issuer = original_issuer
    response = recipient.get(INVITES)
    assert response.status_code == 200, response.text
    assert [item["id"] for item in response.json()["items"]] == [invite_id]
    changed = owner.patch(f"{root}/{invite_id}", json={"roles": ["researcher"]})
    assert changed.status_code == 200, changed.text
    accepted = recipient.post(f"{INVITES}/{invite_id}/accept")
    assert accepted.status_code == 204, accepted.text
    assert recipient.post(f"{INVITES}/{invite_id}/accept").status_code == 404
    listing = recipient.get(f"/api/v1/workspaces/{workspace_id}").json()
    assert listing["my_roles"] == ["researcher"]
    assert recipient.get(INVITES).json()["items"] == []
    with Session(engine) as db:
        events = db.scalars(select(AuditEvent).where(AuditEvent.resource_id == invite_id)).all()
        assert {item.action for item in events} >= {
            "workspace.member_invited",
            "workspace.invitation_accepted",
        }
        assert all(item.event_metadata == {} for item in events)


def test_membership_roles_revocation_and_expiry(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    workspace = tenants["ws_a"]
    root = _path(workspace, "members")
    owner_id = tenants["user_a"]
    admin_id = tenants["user_b"]
    owner = client_as(owner_id)
    admin = client_as(admin_id)
    assert admin.get(root).status_code == 404
    _add_member(engine, workspace, admin_id, "admin")
    assert admin.patch(f"{root}/{owner_id}", json={"roles": ["viewer"]}).status_code == 403
    assert admin.patch(f"{root}/{admin_id}", json={"roles": ["owner"]}).status_code == 403
    assert admin.delete(f"{root}/{owner_id}").status_code == 403
    assert (
        admin.post(root, headers=MEMBER_KEY, json={"email": EMAIL, "roles": ["owner"]}).status_code
        == 403
    )
    assert owner.delete(f"{root}/{owner_id}").status_code == 409
    invite_id = _invite(admin, workspace, ["viewer"])
    with Session(engine) as db, db.begin():
        row = db.get(WorkspaceInvitation, UUID(invite_id))
        assert row is not None
        row.expires_at = utcnow() - timedelta(seconds=1)
    next_key = {"Idempotency-Key": "another-invite"}
    response = admin.post(root, headers=next_key, json={"email": EMAIL, "roles": ["viewer"]})
    assert response.status_code == 201, response.text
    assert response.json()["user_id"] != invite_id
    revoked = admin.delete(f"{root}/{response.json()['user_id']}")
    assert revoked.status_code == 204, revoked.text
    assert owner.patch(f"{root}/{admin_id}", json={"roles": ["viewer"]}).status_code == 200
    assert admin.get(root).status_code == 403
    assert owner.delete(f"{root}/{admin_id}").status_code == 204
    assert admin.get(root).status_code == 404


def test_concurrent_owner_demotions_keep_one_owner(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    workspace = tenants["ws_a"]
    _add_member(engine, workspace, tenants["user_b"], "owner")
    actors = [tenants["user_a"], tenants["user_b"]]
    clients = [client_as(actor) for actor in actors]
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [
            pool.submit(api.patch, _path(workspace, f"members/{actor}"), json={"roles": ["viewer"]})
            for api, actor in zip(clients, actors, strict=True)
        ]
        assert sorted(job.result().status_code for job in jobs) == [200, 409]


def test_restricted_case_hides_data_and_retry_after_access_revocation(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    workspace = tenants["ws_a"]
    other = tenants["user_b"]
    owner = client_as(tenants["user_a"])
    researcher = client_as(other)
    _add_member(engine, workspace, other, "researcher")
    root = _path(workspace, "cases")
    body = {
        "title": "Synthetic access test",
        "subject_pseudonym": "CASE-ACL-001",
        "data_classification": "SYNTHETIC",
    }
    created = researcher.post(root, json=body, headers=CASE_KEY)
    assert created.status_code == 201, created.text
    case_id = created.json()["id"]
    detail = f"{root}/{case_id}"
    access = f"{detail}/access"
    etag = {"If-Match": created.headers["etag"]}
    assert (
        researcher.put(access, json={"restricted": True, "user_ids": []}, headers=etag).status_code
        == 422
    )
    selected = owner.put(access, json={"restricted": True, "user_ids": [str(other)]}, headers=etag)
    assert selected.status_code == 200, selected.text
    assert researcher.get(detail).status_code == 200
    assert (
        owner.put(access, json={"restricted": True, "user_ids": []}, headers=etag).status_code
        == 412
    )
    configured = owner.get(access)
    assert configured.json() == {"restricted": True, "user_ids": [str(other)]}
    assert (
        owner.put(
            access,
            json={"restricted": True, "user_ids": []},
            headers={"If-Match": configured.headers["etag"]},
        ).status_code
        == 200
    )
    assert researcher.get(root).json()["items"] == []
    assert researcher.get(detail).status_code == 404
    assert researcher.patch(detail, json={"title": "Denied"}, headers=etag).status_code == 404
    assert researcher.post(root, json=body, headers=CASE_KEY).status_code == 404
    assert owner.get(detail).status_code == 200
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE vaidya_app"))
        set_tenant_context(connection, user_id=other, workspace_id=workspace)
        assert (
            connection.scalar(select(CaseRecord.id).where(CaseRecord.id == UUID(case_id))) is None
        )
        assert (
            connection.scalar(
                select(CaseCreationResponse.case_id).where(
                    CaseCreationResponse.case_id == UUID(case_id),
                )
            )
            is None
        )
    with Session(engine) as db:
        overrides = db.scalars(
            select(AuditEvent).where(
                AuditEvent.action == "case.access_override",
                AuditEvent.case_id == UUID(case_id),
            )
        ).all()
        assert len(overrides) >= 2
        assert all(event.actor_id == str(tenants["user_a"]) for event in overrides)


def test_removing_membership_clears_case_grants(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    workspace = tenants["ws_a"]
    other = tenants["user_b"]
    owner = client_as(tenants["user_a"])
    _add_member(engine, workspace, other, "viewer")
    root = _path(workspace, "cases")
    created = owner.post(
        root,
        json={
            "title": "Synthetic access test",
            "subject_pseudonym": "CASE-ACL-002",
            "data_classification": "SYNTHETIC",
        },
        headers=CASE_KEY,
    )
    assert created.status_code == 201, created.text
    access = f"{root}/{created.json()['id']}/access"
    assert (
        owner.put(
            access,
            json={"restricted": True, "user_ids": [str(other)]},
            headers={"If-Match": created.headers["etag"]},
        ).status_code
        == 200
    )
    assert owner.delete(_path(workspace, f"members/{other}")).status_code == 204
    assert owner.get(access).json() == {"restricted": True, "user_ids": []}
    with pytest.raises(DBAPIError, match="Cannot downgrade while restricted cases exist"):
        command.downgrade(alembic_config(), "0004")


def test_case_replay_is_preserved_through_migration(
    client_as: Callable[[UUID | None], TestClient],
    tenants: dict[str, UUID],
) -> None:
    api = client_as(tenants["user_a"])
    root = _path(tenants["ws_a"], "cases")
    body = {
        "title": "Synthetic migration test",
        "subject_pseudonym": "MIG-005",
        "data_classification": "SYNTHETIC",
    }
    created = api.post(root, headers=CASE_KEY, json=body)
    assert created.status_code == 201, created.text
    command.downgrade(alembic_config(), "0004")
    command.upgrade(alembic_config(), "head")
    # A fresh connection avoids cached prepared plans referencing the old table shape.
    replay = client_as(tenants["user_a"]).post(root, headers=CASE_KEY, json=body)
    assert replay.status_code == 201, replay.text
    assert replay.json() == created.json()
