from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, ForeignKeyConstraint, Index, String, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models import Base, utcnow


class CaseRecord(Base):
    __tablename__ = "cases"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "created_by"],
            ["workspace_members.workspace_id", "workspace_members.user_id"],
        ),
        UniqueConstraint("workspace_id", "id"),
        UniqueConstraint("workspace_id", "subject_pseudonym"),
        CheckConstraint(
            "data_classification IN ('SYNTHETIC', 'DEIDENTIFIED')", name="classification"
        ),
        CheckConstraint("status IN ('OPEN', 'CLOSED', 'ARCHIVED')", name="status"),
        CheckConstraint("length(btrim(title)) > 0", name="title_not_blank"),
        CheckConstraint("version >= 1", name="version_positive"),
        Index(
            "ix_cases_workspace_created_id",
            "workspace_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index("ix_cases_workspace_created_by", "workspace_id", "created_by"),
        Index(
            "ix_cases_erasure_pending",
            "workspace_id",
            "id",
            postgresql_where=text("erasure_requested_at IS NOT NULL AND erased_at IS NULL"),
        ),
        Index(
            "ix_cases_workspace_status_updated_at",
            "workspace_id",
            "status",
            text("updated_at DESC"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    workspace_id: Mapped[UUID]
    created_by: Mapped[UUID]
    correlation_id: Mapped[UUID]
    schema_version: Mapped[str] = mapped_column(String(16))
    title: Mapped[str] = mapped_column(String(200))
    subject_pseudonym: Mapped[str] = mapped_column(String(64))
    data_classification: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(16), default="OPEN", server_default="OPEN")
    restricted: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    legal_hold: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    erasure_requested_at: Mapped[datetime | None]
    erased_at: Mapped[datetime | None]
    version: Mapped[int] = mapped_column(default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(default=utcnow, server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(
        default=utcnow, onupdate=utcnow, server_default=text("now()")
    )

    __mapper_args__ = {"version_id_col": version}  # noqa: RUF012 - SQLAlchemy configuration


class CaseMember(Base):
    __tablename__ = "case_members"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id", "case_id"], ["cases.workspace_id", "cases.id"]),
        ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["workspace_members.workspace_id", "workspace_members.user_id"],
        ),
        Index("ix_case_members_workspace_user", "workspace_id", "user_id"),
    )

    workspace_id: Mapped[UUID] = mapped_column(primary_key=True)
    case_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(primary_key=True)


class CaseCreation(Base):
    __tablename__ = "case_creations"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            ["workspace_members.workspace_id", "workspace_members.user_id"],
        ),
        Index("ix_case_creations_expires_at", "expires_at"),
    )

    workspace_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    request_digest: Mapped[str] = mapped_column(String(64))
    has_response: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    expires_at: Mapped[datetime]


class CaseCreationResponse(Base):
    __tablename__ = "case_creation_responses"
    __table_args__ = (
        ForeignKeyConstraint(
            ["workspace_id", "user_id", "key"],
            ["case_creations.workspace_id", "case_creations.user_id", "case_creations.key"],
        ),
        ForeignKeyConstraint(["workspace_id", "case_id"], ["cases.workspace_id", "cases.id"]),
        Index("ix_case_creation_responses_workspace_case", "workspace_id", "case_id"),
        Index("ix_case_creation_responses_expires_at", "expires_at"),
    )

    workspace_id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    expires_at: Mapped[datetime] = mapped_column(primary_key=True)
    case_id: Mapped[UUID]
    response: Mapped[dict[str, Any]]
