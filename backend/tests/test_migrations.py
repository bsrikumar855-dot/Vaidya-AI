"""Schema tests. They need a disposable PostgreSQL database in TEST_DATABASE_URL: its public
schema is dropped and rebuilt."""

import os
from collections.abc import Callable, Iterator
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, Engine, func, inspect, select, text
from sqlalchemy.exc import DBAPIError, IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from app.database import (
    SCHEMA_REVISION,
    AuditEvent,
    DatabaseNotReadyError,
    User,
    Workspace,
    WorkspaceMember,
    build_engine,
    check_database,
    set_tenant_context,
)

BACKEND = Path(__file__).parents[1]
URL = os.environ.get("TEST_DATABASE_URL")
needs_database = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")


def alembic_config() -> Config:
    return Config(BACKEND / "alembic.ini")


def test_schema_revision_matches_alembic_head() -> None:
    assert ScriptDirectory.from_config(alembic_config()).get_current_head() == SCHEMA_REVISION


def test_unreachable_database_is_reported_without_connection_details() -> None:
    engine = build_engine("postgresql+psycopg://secretuser:pw@127.0.0.1:1/none")
    with pytest.raises(DatabaseNotReadyError) as exc:
        check_database(engine)
    assert "secretuser" not in str(exc.value) and "127.0.0.1" not in str(exc.value)


@pytest.fixture
def empty(monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    assert URL
    monkeypatch.setenv("DATABASE_URL", URL)
    engine = build_engine(URL)
    with engine.begin() as c:
        c.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
        c.execute(text("GRANT USAGE ON SCHEMA public TO PUBLIC"))
    yield engine
    engine.dispose()


@pytest.fixture
def engine(empty: Engine) -> Engine:
    command.upgrade(alembic_config(), "head")
    return empty


@pytest.fixture
def tenants(engine: Engine) -> dict[str, UUID]:
    """Two workspaces, A and B, each with one owner and one audit event."""
    ids = {k: uuid4() for k in ("user_a", "user_b", "ws_a", "ws_b")}
    with Session(engine) as s, s.begin():
        for k in "ab":
            user, ws = ids[f"user_{k}"], ids[f"ws_{k}"]
            s.add(User(id=user, oidc_issuer="https://idp.invalid", oidc_subject=k))
            s.flush()
            s.add(Workspace(id=ws, name=f"Workspace {k}", created_by=user))
            s.flush()
            s.add(WorkspaceMember(workspace_id=ws, user_id=user, roles=["owner"], status="ACTIVE"))
            s.add(audit(ws))
    return ids


def audit(workspace_id: UUID | None, action: str = "workspace.created") -> AuditEvent:
    return AuditEvent(
        schema_version="1.0.0",
        workspace_id=workspace_id,
        correlation_id=uuid4(),
        actor_type="SYSTEM",
        action=action,
        resource_type="workspace",
        outcome="SUCCESS",
        provenance={
            "produced_by": "test",
            "producer_version": "1.0.0",
            "source_artifact_ids": [],
            "parent_ids": [],
            "notes": None,
        },
    )


@pytest.fixture
def as_app(
    engine: Engine, tenants: dict[str, UUID]
) -> Iterator[Callable[[str, str | None], Connection]]:
    """Connection acting as the non-owner application role, inside a rolled-back transaction."""
    with engine.connect() as c:

        def enter(user: str, workspace: str | None) -> Connection:
            c.execute(text("SET LOCAL ROLE vaidya_app"))
            set_tenant_context(
                c, user_id=tenants[user], workspace_id=tenants[workspace] if workspace else None
            )
            return c

        yield enter
        c.rollback()


@needs_database
@pytest.mark.integration
class TestMigrations:
    def test_uninitialised_schema_is_not_ready(self, empty: Engine) -> None:
        with pytest.raises(DatabaseNotReadyError, match="not initialised"):
            check_database(empty)

    def test_upgrade_then_ready(self, engine: Engine) -> None:
        check_database(engine)
        assert set(inspect(engine).get_table_names()) == {
            "alembic_version", "users", "workspaces", "workspace_members", "audit_events",
            "auth_sessions", "oidc_login_attempts", "workspace_creations",
            "cases", "case_creations", "case_creation_responses", "case_members", "workspace_invitations",
            "artifacts",
        }  # fmt: skip

    def test_wrong_revision_is_not_ready(self, engine: Engine) -> None:
        with engine.begin() as c:
            c.execute(text("UPDATE alembic_version SET version_num = '0000'"))
        with pytest.raises(DatabaseNotReadyError, match="0000"):
            check_database(engine)

    def test_models_match_migrations(self, engine: Engine) -> None:
        command.check(alembic_config())

    def test_downgrade_removes_everything_and_can_be_reapplied(self, engine: Engine) -> None:
        command.downgrade(alembic_config(), "base")
        assert inspect(engine).get_table_names() == ["alembic_version"]
        with engine.connect() as c:
            assert (
                c.scalar(
                    text("SELECT count(*) FROM pg_proc WHERE proname='audit_events_reject_change'")
                )
                == 0
            )
        command.upgrade(alembic_config(), "head")
        check_database(engine)


@needs_database
@pytest.mark.integration
class TestConstraints:
    @pytest.mark.parametrize(
        "statement",
        [
            "UPDATE audit_events SET outcome = 'DENIED'",
            "DELETE FROM audit_events",
            "TRUNCATE audit_events",
        ],
    )
    def test_audit_is_append_only_even_for_the_owner(
        self, engine: Engine, tenants: dict[str, UUID], statement: str
    ) -> None:
        with pytest.raises(DBAPIError, match="append-only"), engine.begin() as c:
            c.execute(text(statement))

    @pytest.mark.parametrize(
        "statement",
        [
            "UPDATE workspace_members SET roles = '{superuser}'",
            "UPDATE workspace_members SET roles = '{}'",
            "UPDATE workspaces SET name = '  '",
            "DELETE FROM users",
            "DELETE FROM workspaces",
            "UPDATE users SET oidc_subject = 'same'",
        ],
    )
    def test_invalid_change_is_rejected(
        self, engine: Engine, tenants: dict[str, UUID], statement: str
    ) -> None:
        with pytest.raises(IntegrityError), engine.begin() as c:
            c.execute(text(statement))

    def test_malformed_audit_action_is_rejected(
        self, engine: Engine, tenants: dict[str, UUID]
    ) -> None:
        with pytest.raises(IntegrityError), Session(engine) as s, s.begin():
            s.add(audit(tenants["ws_a"], action="Not Dotted"))


@needs_database
@pytest.mark.integration
class TestRowLevelSecurity:
    def test_no_context_sees_nothing(self, engine: Engine, tenants: dict[str, UUID]) -> None:
        with engine.connect() as c:
            c.execute(text("SET LOCAL ROLE vaidya_app"))
            for model in (Workspace, WorkspaceMember, AuditEvent):
                assert c.scalar(select(func.count()).select_from(model)) == 0

    def test_only_the_current_workspace_is_visible(self, as_app, tenants) -> None:
        c = as_app("user_a", "ws_a")
        assert list(c.scalars(select(Workspace.id))) == [tenants["ws_a"]]
        for model in (WorkspaceMember, AuditEvent):
            assert set(c.scalars(select(model.workspace_id))) == {tenants["ws_a"]}

    def test_workspace_root_is_invisible_to_a_nonmember(self, as_app, tenants) -> None:
        c = as_app("user_a", "ws_b")
        assert c.scalar(select(Workspace.name).where(Workspace.id == tenants["ws_b"])) is None

    def test_user_finds_own_memberships_before_choosing_a_workspace(self, as_app, tenants) -> None:
        c = as_app("user_b", None)
        assert list(c.scalars(select(WorkspaceMember.workspace_id))) == [tenants["ws_b"]]

    def test_cannot_change_another_workspace(self, as_app, tenants) -> None:
        c = as_app("user_a", "ws_a")
        changed = c.execute(
            text("UPDATE workspace_members SET roles = '{viewer}' WHERE workspace_id = :w"),
            {"w": tenants["ws_b"]},
        )
        assert changed.rowcount == 0

    def test_cannot_join_another_workspace(self, as_app, tenants) -> None:
        c = as_app("user_a", "ws_a")
        with pytest.raises(ProgrammingError, match="row-level security"):
            c.execute(
                WorkspaceMember.__table__.insert().values(
                    workspace_id=tenants["ws_b"], user_id=tenants["user_a"], roles=["owner"]
                )
            )

    def test_cannot_forge_audit_for_another_workspace(self, as_app, tenants) -> None:
        with Session(as_app("user_a", "ws_a")) as s:
            s.add(audit(tenants["ws_a"]))
            s.add(audit(None, "auth.sign_in"))
            s.flush()
            s.add(audit(tenants["ws_b"]))
            with pytest.raises(ProgrammingError, match="row-level security"):
                s.flush()

    def test_application_role_cannot_delete_audit_rows(self, as_app, tenants) -> None:
        with pytest.raises(ProgrammingError, match="permission denied"):
            as_app("user_a", "ws_a").execute(text("DELETE FROM audit_events"))
