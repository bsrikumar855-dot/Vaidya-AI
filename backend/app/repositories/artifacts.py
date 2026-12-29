from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from uuid import UUID

from sqlalchemy import ColumnElement, Engine, func, select, text, tuple_, update
from sqlalchemy.orm import Session

from app.core.exceptions.errors import AppError
from app.database.artifact_records import ArtifactRecord
from app.database.models import utcnow
from vaidya_contracts.models import ErrorCode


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
    lock_id = func.hashtextextended(f"artifact:{workspace}:{case}:{user}:{key}", 0)
    with bind.connect() as connection:
        acquired = connection.scalar(select(func.pg_try_advisory_lock(lock_id)))
        connection.commit()
        if not acquired:
            raise AppError(
                409,
                ErrorCode.CONFLICT,
                "This artifact upload is in progress.",
                headers={"Retry-After": "1"},
            )
        try:
            with Session(connection, expire_on_commit=False) as session:
                yield session
        finally:
            try:
                connection.rollback()
                connection.execute(select(func.pg_advisory_unlock(lock_id)))
                connection.commit()
            except Exception:
                connection.invalidate()
                raise


def find(db: Session, workspace: UUID, artifact: UUID) -> ArtifactRecord | None:
    return db.scalar(
        select(ArtifactRecord).where(
            ArtifactRecord.workspace_id == workspace, ArtifactRecord.id == artifact
        )
    )


def list_for_case(
    db: Session, workspace: UUID, case: UUID, limit: int, before: tuple[datetime, UUID] | None
) -> list[ArtifactRecord]:
    query = select(ArtifactRecord).where(
        ArtifactRecord.workspace_id == workspace,
        ArtifactRecord.case_id == case,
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


def pending_quarantine_cleanup(
    db: Session, limit: int, after: UUID | None
) -> list[tuple[UUID, int, str]]:
    query = select(ArtifactRecord.id, ArtifactRecord.size_bytes, ArtifactRecord.sha256).where(
        *_needs_quarantine_cleanup()
    )
    if after is not None:
        query = query.where(ArtifactRecord.id > after)
    return [
        (artifact, size, digest)
        for artifact, size, digest in db.execute(query.order_by(ArtifactRecord.id).limit(limit))
    ]


def use_quarantine_cleanup_role(db: Session) -> None:
    db.execute(text("SET LOCAL ROLE vaidya_quarantine_cleanup"))


def mark_quarantine_cleared(db: Session, artifact: UUID) -> None:
    db.execute(
        update(ArtifactRecord)
        .where(ArtifactRecord.id == artifact, *_needs_quarantine_cleanup())
        .values(quarantine_cleared_at=utcnow())
    )
