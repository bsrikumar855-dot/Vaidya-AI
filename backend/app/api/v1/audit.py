from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query

from app.api.v1.workspaces import Database, Identity
from app.services.audit import AuditPage, list_audit_events

router = APIRouter(prefix="/workspaces/{workspace_id}/admin", tags=["Administration"])


@router.get("/audit-events", operation_id="listAuditEvents")
def audit_events(
    workspace_id: UUID,
    db: Database,
    identity: Identity,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    cursor: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
) -> AuditPage:
    return list_audit_events(db, identity, workspace_id, limit, cursor)
