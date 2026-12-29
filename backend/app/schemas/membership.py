import re
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.workspaces import Role

EMAIL = re.compile(
    r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?"
)


def normalize_email(value: str) -> str:
    value = value.strip()
    if len(value) > 320 or not EMAIL.fullmatch(value):
        raise ValueError("Enter a valid email address.")
    local, domain = value.rsplit("@", 1)
    if len(local) > 64 or len(domain) > 253:
        raise ValueError("Enter a valid email address.")
    return f"{local}@{domain.lower()}"


class MemberUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    roles: list[Role] = Field(min_length=1, max_length=5)

    @field_validator("roles")
    @classmethod
    def unique_roles(cls, roles: list[Role]) -> list[Role]:
        if len(roles) != len(set(roles)):
            raise ValueError("Choose each role at most once.")
        return sorted(roles)


class MemberInvite(MemberUpdate):
    email: str

    @field_validator("email")
    @classmethod
    def valid_email(cls, value: str) -> str:
        return normalize_email(value)


class MemberView(BaseModel):
    user_id: UUID
    display_name: str
    roles: list[Role]
    status: Literal["INVITED", "ACTIVE"]


class MemberPage(BaseModel):
    items: list[MemberView]
    next_cursor: str | None


class InvitationView(BaseModel):
    id: UUID
    workspace_name: str
    roles: list[Role]


class InvitationPage(BaseModel):
    items: list[InvitationView]
    next_cursor: str | None
