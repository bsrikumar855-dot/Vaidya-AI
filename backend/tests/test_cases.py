from collections.abc import Callable
from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.database import AuditEvent, WorkspaceMember
from backend.tests.test_workspaces import client_as as client_as
from backend.tests.test_workspaces import empty as empty
from backend.tests.test_workspaces import engine as engine
from backend.tests.test_workspaces import pytestmark as pytestmark
from backend.tests.test_workspaces import tenants as tenants

CASE_BODY = {
    "title": "Synthetic follow-up",
    "subject_pseudonym": "SYN-001",
    "data_classification": "SYNTHETIC",
}
KEY = {"Idempotency-Key": "case-integration-001"}


def case_path(workspace: UUID) -> str:
    return f"/api/v1/workspaces/{workspace}/cases"


def test_case_lifecycle_and_audit(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    api = client_as(tenants["user_a"])
    root = case_path(tenants["ws_a"])
    created = api.post(root, headers=KEY, json=CASE_BODY)
    assert created.status_code == 201, created.text
    case = created.json()
    assert case["status"] == "OPEN"
    assert api.post(root, headers=KEY, json=CASE_BODY).json() == case
    assert (
        api.post(root, headers=KEY, json={**CASE_BODY, "title": "Different request"}).status_code
        == 409
    )
    assert (
        api.post(root, headers={"Idempotency-Key": "case-second-key"}, json=CASE_BODY).status_code
        == 409
    )
    assert api.get(root).json()["items"] == [case]
    detail = f"{root}/{case['id']}"
    version = api.get(detail).headers["etag"]
    assert api.patch(detail, json={"status": "CLOSED"}).status_code == 428
    updated = api.patch(detail, headers={"If-Match": version}, json={"status": "CLOSED"})
    assert updated.status_code == 200, updated.text
    assert updated.json()["status"] == "CLOSED"
    assert api.post(f"{detail}/archive", headers={"If-Match": version}).status_code == 412
    archived = api.post(f"{detail}/archive", headers={"If-Match": updated.headers["etag"]})
    assert archived.status_code == 200, archived.text
    assert archived.json()["status"] == "ARCHIVED"
    assert api.get(root).json()["items"] == []
    assert api.get(root, params={"include_archived": "true"}).json()["items"] == [archived.json()]
    assert (
        api.patch(
            detail, headers={"If-Match": archived.headers["etag"]}, json={"status": "OPEN"}
        ).status_code
        == 409
    )

    restore = f"{detail}/restore"
    assert api.post(restore).status_code == 428
    assert api.post(restore, headers={"If-Match": updated.headers["etag"]}).status_code == 412
    restored = api.post(restore, headers={"If-Match": archived.headers["etag"]})
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "OPEN"
    assert restored.json()["id"] == case["id"]
    assert restored.headers["etag"] != archived.headers["etag"]
    assert api.get(root).json()["items"] == [restored.json()]
    assert api.post(restore, headers={"If-Match": restored.headers["etag"]}).status_code == 409

    with Session(engine) as db:
        events = db.scalars(
            select(AuditEvent)
            .where(AuditEvent.case_id == UUID(case["id"]))
            .order_by(AuditEvent.created_at)
        ).all()
        assert [event.action for event in events] == [
            "case.created",
            "case.updated",
            "case.archived",
            "case.restored",
        ]
        assert all(not event.event_metadata for event in events)


def test_case_isolation_and_role_boundaries(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    owner = client_as(tenants["user_a"])
    outsider = client_as(tenants["user_b"])
    root = case_path(tenants["ws_a"])
    created = owner.post(root, headers=KEY, json=CASE_BODY)
    assert created.status_code == 201, created.text
    detail = f"{root}/{created.json()['id']}"
    assert client_as(None).get(detail).status_code == 401
    assert outsider.get(detail).status_code == 404
    assert outsider.get(f"{case_path(tenants['ws_b'])}/{created.json()['id']}").status_code == 404

    with Session(engine) as db, db.begin():
        member = WorkspaceMember(
            workspace_id=tenants["ws_a"],
            user_id=tenants["user_b"],
            roles=["viewer"],
            status="ACTIVE",
        )
        db.add(member)
    assert outsider.get(detail).status_code == 200
    assert outsider.post(root, headers=KEY, json=CASE_BODY).status_code == 403

    with Session(engine) as db, db.begin():
        membership = db.get(WorkspaceMember, (tenants["ws_a"], tenants["user_b"]))
        assert membership is not None
        membership.roles = ["researcher"]
    assert (
        outsider.post(
            f"{detail}/archive", headers={"If-Match": created.headers["etag"]}
        ).status_code
        == 403
    )
    own_case = outsider.post(root, headers=KEY, json={**CASE_BODY, "subject_pseudonym": "SYN-002"})
    assert own_case.status_code == 201, own_case.text
    assert (
        outsider.post(
            f"{root}/{own_case.json()['id']}/archive",
            headers={"If-Match": own_case.headers["etag"]},
        ).status_code
        == 200
    )
    archived = owner.post(f"{detail}/archive", headers={"If-Match": created.headers["etag"]})
    assert archived.status_code == 200, archived.text
    headers = {"If-Match": archived.headers["etag"]}
    assert outsider.post(f"{detail}/restore", headers=headers).status_code == 403
    assert (
        outsider.post(
            f"{case_path(tenants['ws_b'])}/{created.json()['id']}/restore", headers=headers
        ).status_code
        == 404
    )

    restricted = owner.put(
        f"{detail}/access", json={"restricted": True, "user_ids": []}, headers=headers
    )
    assert restricted.status_code == 200, restricted.text
    restricted_headers = {"If-Match": restricted.headers["etag"]}
    assert outsider.post(f"{detail}/restore", headers=restricted_headers).status_code == 404
    assert owner.post(f"{detail}/restore", headers=restricted_headers).status_code == 200
    assert outsider.get(detail).status_code == 404
    version = owner.get(detail).headers["etag"]
    archived = owner.post(f"{detail}/archive", headers={"If-Match": version})
    assert archived.status_code == 200
    assert owner.delete(detail).status_code == 202
    assert (
        owner.post(f"{detail}/restore", headers={"If-Match": archived.headers["etag"]}).status_code
        == 404
    )


def test_case_input_and_cursor_scope(
    client_as: Callable[[UUID | None], TestClient], tenants: dict[str, UUID]
) -> None:
    api = client_as(tenants["user_a"])
    root = case_path(tenants["ws_a"])
    assert (
        api.post(
            root, headers=KEY, json={**CASE_BODY, "subject_pseudonym": "bad spacing"}
        ).status_code
        == 422
    )
    assert api.post(root, headers=KEY, json=CASE_BODY).status_code == 201
    assert (
        api.post(
            root,
            headers={"Idempotency-Key": "case-second-key"},
            json={**CASE_BODY, "subject_pseudonym": "SYN-002"},
        ).status_code
        == 201
    )
    page = api.get(root, params={"limit": 1}).json()
    assert page["next_cursor"]
    second_page = api.get(root, params={"limit": 1, "cursor": page["next_cursor"]}).json()
    assert second_page["items"][0]["subject_pseudonym"] == "SYN-001"
    assert api.get("/api/v1/workspaces", params={"cursor": page["next_cursor"]}).status_code == 422
