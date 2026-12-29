from uuid import UUID

from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.exc import SQLAlchemyError

# Must equal the Alembic head; tests/test_migrations.py enforces it. A constant keeps the check
# working in images that do not ship the migrations directory.
SCHEMA_REVISION = "0007"


class DatabaseNotReadyError(RuntimeError):
    """Database is unreachable or its schema is not at SCHEMA_REVISION."""


def build_engine(url: str) -> Engine:
    return create_engine(
        url, pool_pre_ping=True, hide_parameters=True, connect_args={"connect_timeout": 2}
    )


def check_database(engine: Engine) -> None:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
            if connection.scalar(text("SELECT to_regclass('alembic_version')")) is None:
                raise DatabaseNotReadyError("database schema is not initialised")
            revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
    except SQLAlchemyError as exc:
        # The driver message can contain host and user names, so it stays in __cause__ only.
        raise DatabaseNotReadyError("database is unreachable") from exc
    if revision != SCHEMA_REVISION:
        raise DatabaseNotReadyError(
            f"database schema is at revision {revision}, expected {SCHEMA_REVISION}"
        )


def set_tenant_context(
    connection: Connection, *, user_id: UUID, workspace_id: UUID | None = None
) -> None:
    """Set the transaction-local identity read by the row-level security policies."""
    connection.execute(
        text(
            "SELECT set_config('app.user_id', :user_id, true),"
            " set_config('app.workspace_id', :workspace_id, true)"
        ),
        {"user_id": str(user_id), "workspace_id": str(workspace_id) if workspace_id else ""},
    )
