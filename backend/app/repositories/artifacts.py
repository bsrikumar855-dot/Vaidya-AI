from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, Engine, Select, select, text, tuple_, update
from sqlalchemy.orm import Session

from app.database.artifact_records import ArtifactRecord
from app.database.case_records import CaseRecord
from app.database.models import utcnow
from app.repositories.case_locks import session_lock


@contextmanager
def upload_session(
    db: Session, workspace: UUID, case: UUID, user: UUID, key: str
) -> Iterator[Session]:
    # The lock follows one connection across the reservation and finalization transactions.
    # Storage operations run while the connection is idle, without an open transaction.
    bind = db.get_bind()
    db.rollback()
    if not isinstance(bind, Engine):
        raise RuntimeError("Artifact uploads require a PostgreSQL engine.")
    with (
        bind.connect() as connection,
        session_lock(connection, f"case-storage:{case}", shared=True),
        session_lock(connection, f"artifact:{workspace}:{case}:{user}:{key}"),
        Session(connection, expire_on_commit=False) as session,
    ):
        yield session


def find(
    db: Session, workspace: UUID, artifact: UUID, *, include_erasure: bool = False
) -> ArtifactRecord | None:
    query = (
        select(ArtifactRecord)
        .join(
            CaseRecord,
            (CaseRecord.workspace_id == ArtifactRecord.workspace_id)
            & (CaseRecord.id == ArtifactRecord.case_id),
        )
        .where(ArtifactRecord.workspace_id == workspace, ArtifactRecord.id == artifact)
    )
    if not include_erasure:
        query = query.where(
            CaseRecord.erasure_requested_at.is_(None), ArtifactRecord.erasure_requested_at.is_(None)
        )
    return db.scalar(query)


def list_for_case(
    db: Session, workspace: UUID, case: UUID, limit: int, before: tuple[datetime, UUID] | None
) -> list[ArtifactRecord]:
    query = select(ArtifactRecord).where(
        ArtifactRecord.workspace_id == workspace,
        ArtifactRecord.case_id == case,
        ArtifactRecord.erasure_requested_at.is_(None),
    )
    if before is not None:
        query = query.where(tuple_(ArtifactRecord.created_at, ArtifactRecord.id) < before)
    return list(
        db.scalars(
            query.order_by(ArtifactRecord.created_at.desc(), ArtifactRecord.id.desc()).limit(limit)
        )
    )


def find_retry(
    db: Session, workspace: UUID, case: UUID, owner: UUID, key: str
) -> ArtifactRecord | None:
    return db.scalar(
        select(ArtifactRecord).where(
            ArtifactRecord.workspace_id == workspace,
            ArtifactRecord.case_id == case,
            ArtifactRecord.uploaded_by == owner,
            ArtifactRecord.idempotency_key == key,
        )
    )


def insert(db: Session, row: ArtifactRecord) -> None:
    db.add(row)
    db.flush()


def _needs_quarantine_cleanup() -> tuple[ColumnElement[bool], ColumnElement[bool]]:
    return (
        ArtifactRecord.validation_status == "ACCEPTED",
        ArtifactRecord.quarantine_cleared_at.is_(None),
    )


def _quarantine_cleanup_rows() -> Select[UUID, UUID, int, str]:
    return (
        select(
            ArtifactRecord.id,
            ArtifactRecord.case_id,
            ArtifactRecord.size_bytes,
            ArtifactRecord.sha256,
        )
        .join(
            CaseRecord,
            (CaseRecord.id == ArtifactRecord.case_id)
            & (CaseRecord.workspace_id == ArtifactRecord.workspace_id),
        )
        .where(*_needs_quarantine_cleanup(), ArtifactRecord.erasure_requested_at.is_(None))
    )


def pending_quarantine_cleanup(
    db: Session, limit: int, after: UUID | None
) -> list[tuple[UUID, UUID, int, str]]:
    query = _quarantine_cleanup_rows()
    if after is not None:
        query = query.where(ArtifactRecord.id > after)
    return [
        (artifact, case, size, digest)
        for artifact, case, size, digest in db.execute(
            query.order_by(ArtifactRecord.id).limit(limit)
        )
    ]


def can_clear_quarantine(db: Session, artifact: UUID) -> bool:
    return db.scalar(_quarantine_cleanup_rows().where(ArtifactRecord.id == artifact)) is not None


def use_quarantine_cleanup_role(db: Session) -> None:
    db.execute(text("SET LOCAL ROLE vaidya_quarantine_cleanup"))


def mark_quarantine_cleared(db: Session, artifact: UUID) -> None:
    db.execute(
        update(ArtifactRecord)
        .where(ArtifactRecord.id == artifact, *_needs_quarantine_cleanup())
        .values(quarantine_cleared_at=utcnow())
    )
