from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import select, tuple_
from sqlalchemy.orm import Session

from app import __version__
from app.core.telemetry.logging import correlation_id_var
from app.database import AuditEvent
from app.database.models import utcnow
from vaidya_contracts import validate


def list_events(
    db: Session, workspace_id: UUID, limit: int, before: tuple[datetime, UUID] | None
) -> list[AuditEvent]:
    query = select(AuditEvent).where(AuditEvent.workspace_id == workspace_id)
    if before is not None:
        query = query.where(tuple_(AuditEvent.created_at, AuditEvent.id) < before)
    return list(
        db.scalars(query.order_by(AuditEvent.created_at.desc(), AuditEvent.id.desc()).limit(limit))
    )


def record_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    outcome: str,
    user_id: UUID | None = None,
    workspace_id: UUID | None = None,
    case_id: UUID | None = None,
    resource_id: UUID | None = None,
    reason: str | None = None,
) -> None:
    correlation = correlation_id_var.get()
    event = AuditEvent(
        id=uuid4(),
        schema_version="1.0.0",
        created_at=utcnow(),
        workspace_id=workspace_id,
        case_id=case_id,
        correlation_id=UUID(correlation) if correlation else uuid4(),
        actor_type="USER" if user_id else "SYSTEM",
        actor_id=str(user_id) if user_id else None,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id else None,
        outcome=outcome,
        provenance={
            "produced_by": "api",
            "producer_version": __version__,
            "source_artifact_ids": [],
            "parent_ids": [],
            "notes": None,
        },
        event_metadata={"reason": reason} if reason else {},
    )
    validate(
        "AuditEvent",
        {
            "schema_version": event.schema_version,
            "id": str(event.id),
            "workspace_id": str(event.workspace_id) if event.workspace_id else None,
            "case_id": str(event.case_id) if event.case_id else None,
            "correlation_id": str(event.correlation_id),
            "created_at": event.created_at.isoformat(),
            "provenance": event.provenance,
            "actor_type": event.actor_type,
            "actor_id": event.actor_id,
            "action": event.action,
            "resource_type": event.resource_type,
            "resource_id": event.resource_id,
            "outcome": event.outcome,
            "metadata": event.event_metadata,
        },
    )
    db.add(event)


def record_workspace_event(
    db: Session, user_id: UUID, workspace_id: UUID, action: str, *, denied: bool = False
) -> None:
    record_event(
        db,
        action=action,
        resource_type="workspace",
        outcome="DENIED" if denied else "SUCCESS",
        user_id=user_id,
        workspace_id=None if denied else workspace_id,
        resource_id=workspace_id,
    )
