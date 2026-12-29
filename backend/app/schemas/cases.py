from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from vaidya_contracts.models import ClinicalCase

Title = Annotated[str, Field(min_length=1, max_length=200, pattern=r"^[^\x00-\x1f\x7f]+$")]


class CaseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Title
    subject_pseudonym: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    data_classification: Literal["SYNTHETIC", "DEIDENTIFIED"]


class CaseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: Title | None = None
    status: Literal["OPEN", "CLOSED"] | None = None

    @model_validator(mode="after")
    def require_a_change(self) -> Self:
        if not self.model_fields_set or any(
            getattr(self, name) is None for name in self.model_fields_set
        ):
            raise ValueError("Provide a title, a status, or both.")
        return self


class CasePage(BaseModel):
    items: list[ClinicalCase]
    next_cursor: str | None


class CaseAccess(BaseModel):
    model_config = ConfigDict(extra="forbid")

    restricted: bool
    user_ids: list[UUID] = Field(max_length=80)

    @model_validator(mode="after")
    def check_list(self) -> Self:
        if len(self.user_ids) != len(set(self.user_ids)):
            raise ValueError("List each member once.")
        if not self.restricted and self.user_ids:
            raise ValueError("An unrestricted case has an empty access list.")
        return self
