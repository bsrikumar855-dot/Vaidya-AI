"""PostgreSQL access: metadata, engine construction and schema verification."""

from app.database.engine import (
    SCHEMA_REVISION,
    DatabaseNotReadyError,
    build_engine,
    check_database,
    set_tenant_context,
)
from app.database.models import AuditEvent, Base, User, Workspace, WorkspaceMember

__all__ = [
    "SCHEMA_REVISION",
    "AuditEvent",
    "Base",
    "DatabaseNotReadyError",
    "User",
    "Workspace",
    "WorkspaceMember",
    "build_engine",
    "check_database",
    "set_tenant_context",
]
