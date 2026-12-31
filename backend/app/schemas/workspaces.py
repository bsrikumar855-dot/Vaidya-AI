from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["owner", "admin", "clinician_reviewer", "researcher", "viewer"]


class WorkspaceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120, pattern=r"^[^\x00-\x1f\x7f]+$")


class WorkspaceView(BaseModel):
    id: UUID
    name: str
    my_roles: list[Role]
    created_at: datetime


class WorkspacePage(BaseModel):
    items: list[WorkspaceView]
    next_cursor: str | None
