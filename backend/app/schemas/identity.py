from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.workspaces import Role


class SessionMembership(BaseModel):
    workspace_id: UUID
    roles: list[Role]


class SessionView(BaseModel):
    user_id: UUID
    display_name: str
    expires_at: datetime
    csrf_token: str
    memberships: list[SessionMembership]
