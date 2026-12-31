from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models import Base, utcnow


class ArtifactRecord(Base):
    __tablename__ = "artifacts"
    __table_args__ = (
        ForeignKeyConstraint(["workspace_id", "case_id"], ["cases.workspace_id", "cases.id"]),
        ForeignKeyConstraint(
            ["workspace_id", "uploaded_by"],
            ["workspace_members.workspace_id", "workspace_members.user_id"],
        ),
        UniqueConstraint("workspace_id", "id"),
        UniqueConstraint("workspace_id", "case_id", "uploaded_by", "idempotency_key"),
        CheckConstraint("size_bytes > 0", name="size_positive"),
        CheckConstraint("validation_status IN ('PENDING', 'ACCEPTED', 'REJECTED')", name="status"),
        CheckConstraint(
            "validation_status <> 'REJECTED' OR rejection_error IS NOT NULL", name="rejection"
        ),
        Index(
            "ix_artifacts_workspace_case_created",
            "workspace_id",
            "case_id",
            text("created_at DESC"),
            text("id DESC"),
        ),
        Index("ix_artifacts_workspace_sha256", "workspace_id", "sha256"),
        Index("ix_artifacts_workspace_uploader", "workspace_id", "uploaded_by"),
        Index(
            "ix_artifacts_quarantine_cleanup",
            "id",
            postgresql_where=text(
                "validation_status = 'ACCEPTED' AND quarantine_cleared_at IS NULL"
            ),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    workspace_id: Mapped[UUID]
    case_id: Mapped[UUID]
    uploaded_by: Mapped[UUID]
    correlation_id: Mapped[UUID]
    created_at: Mapped[datetime] = mapped_column(default=utcnow, server_default=text("now()"))
    kind: Mapped[str] = mapped_column(String(32))
    modality: Mapped[str] = mapped_column(String(24))
    filename: Mapped[str] = mapped_column(String(255))
    media_type: Mapped[str] = mapped_column(String(64))
    size_bytes: Mapped[int] = mapped_column(BigInteger)
    sha256: Mapped[str] = mapped_column(String(64))
    data_classification: Mapped[str] = mapped_column(String(16))
    validation_status: Mapped[str] = mapped_column(
        String(16), default="PENDING", server_default="PENDING"
    )
    rejection_error: Mapped[dict[str, Any] | None]
    idempotency_key: Mapped[str | None] = mapped_column(String(128))
    quarantine_cleared_at: Mapped[datetime | None]
    erasure_requested_at: Mapped[datetime | None]
    erased_at: Mapped[datetime | None]
