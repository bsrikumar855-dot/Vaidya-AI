from datetime import UTC
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from app.core.policies.pagination import decode_cursor, encode_cursor
from app.repositories import audit
from app.repositories import workspaces as workspace_repository
from app.services import workspaces
from app.services.identity import AuthenticatedSession
from vaidya_contracts import parse
from vaidya_contracts.models import AuditEvent, ErrorCode


class AuditPage(BaseModel):
    items: list[AuditEvent]
    next_cursor: str | None


def list_audit_events(
    db: Session, identity: AuthenticatedSession, workspace_id: UUID, limit: int, cursor: str | None
) -> AuditPage:
    workspace, _ = workspaces.get_workspace(db, identity.user_id, workspace_id)
    workspace_repository.scope(db, identity.user_id, workspace_id)
    if not {"owner", "admin"}.intersection(workspace.my_roles):
        audit.record_event(
            db,
            action="audit.access_denied",
            resource_type="audit",
            outcome="DENIED",
            workspace_id=workspace_id,
            user_id=identity.user_id,
        )
        db.commit()
        raise AppError(403, ErrorCode.FORBIDDEN, "Your role cannot read the audit log.")
    scope = b"audit:" + workspace_id.bytes
    rows = audit.list_events(
        db, workspace_id, limit + 1, decode_cursor(identity.cursor_key, scope, cursor)
    )
    items = [
        parse(
            AuditEvent,
            {
                "schema_version": row.schema_version,
                "id": str(row.id),
                "workspace_id": str(workspace_id),
                "case_id": str(row.case_id) if row.case_id else None,
                "correlation_id": str(row.correlation_id),
                "created_at": row.created_at.astimezone(UTC).isoformat(),
                "provenance": row.provenance,
                "actor_type": row.actor_type,
                "actor_id": row.actor_id,
                "action": row.action,
                "resource_type": row.resource_type,
                "resource_id": row.resource_id,
                "outcome": row.outcome,
                "metadata": row.event_metadata,
            },
        )
        for row in rows[:limit]
    ]
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(identity.cursor_key, scope, (last.created_at, last.id))
    return AuditPage(items=items, next_cursor=next_cursor)
