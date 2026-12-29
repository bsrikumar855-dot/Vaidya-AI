from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models import Base


class WorkspaceCreation(Base):
    """A committed response for workspace creation, keyed to the authenticated actor."""

    __tablename__ = "workspace_creations"
    __table_args__ = (Index("ix_workspace_creations_expires_at", "expires_at"),)

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    response: Mapped[dict[str, Any] | None]
    expires_at: Mapped[datetime]
