"""Exercise workspace endpoints against PostgreSQL with application-role RLS enabled."""

from collections.abc import Callable, Iterator
from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from app.api.dependencies import require_csrf_session, require_session
from app.config.settings import Settings
from app.database import AuditEvent, Workspace, WorkspaceMember
from app.main import create_app
from app.services.identity import AuthenticatedSession
from backend.tests.test_migrations import empty as empty
from backend.tests.test_migrations import engine as engine
from backend.tests.test_migrations import needs_database
from backend.tests.test_migrations import tenants as tenants

pytestmark = [needs_database, pytest.mark.integration]

PATH = "/api/v1/workspaces"


@pytest.fixture
def client_as(engine: Engine) -> Iterator[Callable[[UUID | None], TestClient]]:
    # Alembic needs a DDL-capable login. The HTTP connection uses the non-owner role from startup.
    # Only identity and CSRF are stubbed. The real dependencies still acquire scoped sessions.
    app_url = engine.url.update_query_dict({"options": "-c role=vaidya_app"})
    settings = Settings(app_env="test", database_url=app_url.render_as_string(hide_password=False))
    with ExitStack() as stack:

        def connect(user_id: UUID | None) -> TestClient:
            app = create_app(settings)
            if user_id is not None:
                identity = AuthenticatedSession(
                    user_id=user_id,
                    display_name="Test account",
                    expires_at=datetime.now(UTC) + timedelta(hours=1),
                    token_hash="unused",
                    csrf_token="unused",
                    cursor_key=user_id.bytes,
                )

                def current_identity() -> AuthenticatedSession:
                    return identity

                app.dependency_overrides[require_session] = current_identity
                app.dependency_overrides[require_csrf_session] = current_identity
            return stack.enter_context(TestClient(app))

        yield connect


def test_create_workspace_is_idempotent_and_audited(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    api = client_as(tenants["user_a"])
    headers = {"Idempotency-Key": "integration-create"}
    body = {"name": "Synthetic workspace"}
    created = api.post(PATH, json=body, headers=headers)
    assert created.status_code == 201, created.text
    workspace = created.json()
    assert workspace["name"] == body["name"]
    assert workspace["my_roles"] == ["owner"]

    replay = api.post(PATH, json=body, headers=headers)
    assert (replay.status_code, replay.json()) == (201, workspace)
    conflict = api.post(PATH, json={"name": "Different name"}, headers=headers)
    assert (conflict.status_code, conflict.json()["error"]["code"]) == (409, "CONFLICT")

    workspace_id = UUID(workspace["id"])
    with Session(engine) as db:
        persisted = db.get(Workspace, workspace_id)
        assert persisted is not None
        assert not persisted.allow_external_providers
        events = select(AuditEvent).where(AuditEvent.workspace_id == workspace_id)
        event = db.scalars(events).one()
        assert event.action == "workspace.created"
        assert str(event.correlation_id) == created.headers["x-correlation-id"]


def test_workspace_list_excludes_other_tenants_and_paginates(
    client_as: Callable[[UUID | None], TestClient], tenants: dict[str, UUID]
) -> None:
    owner = client_as(tenants["user_a"])
    other = client_as(tenants["user_b"])
    created = owner.post(
        PATH, json={"name": "Second workspace"}, headers={"Idempotency-Key": "integration-second"}
    )
    assert created.status_code == 201, created.text

    first = owner.get(PATH, params={"limit": 1})
    assert first.status_code == 200, first.text
    page = first.json()
    assert [workspace["id"] for workspace in page["items"]] == [created.json()["id"]]
    assert page["next_cursor"]
    next_page = owner.get(PATH, params={"limit": 1, "cursor": page["next_cursor"]})
    assert next_page.status_code == 200, next_page.text
    assert [workspace["id"] for workspace in next_page.json()["items"]] == [str(tenants["ws_a"])]
    assert next_page.json()["next_cursor"] is None

    foreign_cursor = other.get(PATH, params={"cursor": page["next_cursor"]})
    assert foreign_cursor.status_code == 422


def test_workspace_rename_requires_current_etag(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    api = client_as(tenants["user_a"])
    path = f"{PATH}/{tenants['ws_a']}"
    original = api.get(path)
    assert original.status_code == 200, original.text
    original_etag = original.headers["etag"]
    change = {"name": "Updated workspace"}

    assert api.patch(path, json=change).status_code == 428
    renamed = api.patch(path, json=change, headers={"If-Match": original_etag})
    assert renamed.status_code == 200, renamed.text
    assert renamed.headers["etag"] != original_etag
    assert renamed.json()["name"] == change["name"]
    stale = api.patch(path, json={"name": "Stale update"}, headers={"If-Match": original_etag})
    assert stale.status_code == 412
    assert api.get(path).json()["name"] == change["name"]

    with Session(engine) as db:
        changes = (
            select(func.count())
            .select_from(AuditEvent)
            .where(
                AuditEvent.workspace_id == tenants["ws_a"], AuditEvent.action == "workspace.updated"
            )
        )
        assert db.scalar(changes) == 1


def test_anonymous_and_cross_workspace_access_are_refused(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    path = f"{PATH}/{tenants['ws_b']}"
    assert client_as(None).get(path).status_code == 401
    response = client_as(tenants["user_a"]).get(path)
    assert (response.status_code, response.json()["error"]["code"]) == (404, "NOT_FOUND")

    with Session(engine) as db:
        event = db.scalars(
            select(AuditEvent).where(AuditEvent.action == "workspace.access_denied")
        ).one()
        assert event.workspace_id is None
        assert event.resource_id == str(tenants["ws_b"])
        assert event.outcome == "DENIED"


def test_viewer_can_read_but_cannot_rename(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    workspace_id = tenants["ws_a"]
    viewer = tenants["user_b"]
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace_id, user_id=viewer, roles=["viewer"], status="ACTIVE"
            )
        )

    api = client_as(viewer)
    path = f"{PATH}/{workspace_id}"
    result = api.get(path)
    assert result.status_code == 200, result.text
    assert result.json()["my_roles"] == ["viewer"]
    denied = api.patch(path, headers={"If-Match": result.headers["etag"]}, json={"name": "Renamed"})
    assert (denied.status_code, denied.json()["error"]["code"]) == (403, "FORBIDDEN")
    assert api.get(path).json()["name"] == result.json()["name"]


def test_audit_log_requires_workspace_admin_permission(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    workspace_id = tenants["ws_a"]
    path = f"{PATH}/{workspace_id}/admin/audit-events"
    outsider = client_as(tenants["user_b"])
    assert outsider.get(path).status_code == 404
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace_id,
                user_id=tenants["user_b"],
                roles=["viewer"],
                status="ACTIVE",
            )
        )
    assert outsider.get(path).status_code == 403
    owner = client_as(tenants["user_a"])
    first = owner.get(path, params={"limit": 1})
    assert first.status_code == 200, first.text
    page = first.json()
    assert page["items"][0]["action"] == "audit.access_denied"
    assert page["items"][0]["workspace_id"] == str(workspace_id)
    second = owner.get(path, params={"cursor": page["next_cursor"]})
    assert second.status_code == 200, second.text
    assert len(second.json()["items"]) == 1
    assert second.json()["items"][0]["workspace_id"] == str(workspace_id)
