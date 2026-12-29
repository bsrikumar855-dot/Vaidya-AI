from datetime import datetime, timedelta
from uuid import UUID

from sqlalchemy import select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database.case_records import CaseCreation, CaseRecord
from app.database.models import utcnow
from app.repositories.idempotency import lock_creation
from app.schemas.cases import CaseCreate


def list_cases(
    db: Session,
    workspace_id: UUID,
    limit: int,
    before: tuple[datetime, UUID] | None,
    *,
    include_archived: bool,
) -> list[CaseRecord]:
    query = select(CaseRecord).where(CaseRecord.workspace_id == workspace_id)
    if not include_archived:
        query = query.where(CaseRecord.status != "ARCHIVED")
    if before is not None:
        query = query.where(tuple_(CaseRecord.created_at, CaseRecord.id) < before)
    query = query.order_by(CaseRecord.created_at.desc(), CaseRecord.id.desc()).limit(limit)
    return list(db.scalars(query))


def get_case(db: Session, workspace_id: UUID, case_id: UUID) -> CaseRecord | None:
    return db.scalar(
        select(CaseRecord).where(CaseRecord.workspace_id == workspace_id, CaseRecord.id == case_id)
    )


def reserve_creation(
    db: Session, workspace_id: UUID, user_id: UUID, key: str, digest: str
) -> CaseCreation:
    lock_creation(db, f"case-create:{workspace_id}:{user_id}", key)
    now = utcnow()
    values = {"request_digest": digest, "expires_at": now + timedelta(hours=24), "response": None}
    db.execute(
        insert(CaseCreation)
        .values(workspace_id=workspace_id, user_id=user_id, key=key, **values)
        .on_conflict_do_update(
            index_elements=[CaseCreation.workspace_id, CaseCreation.user_id, CaseCreation.key],
            set_=values,
            where=CaseCreation.expires_at <= now,
        )
    )
    return db.execute(
        select(CaseCreation).where(
            CaseCreation.workspace_id == workspace_id,
            CaseCreation.user_id == user_id,
            CaseCreation.key == key,
        )
    ).scalar_one()


def create_case(
    db: Session, workspace_id: UUID, user_id: UUID, correlation_id: UUID, body: CaseCreate
) -> CaseRecord | None:
    case_id = db.scalar(
        insert(CaseRecord)
        .values(
            workspace_id=workspace_id,
            created_by=user_id,
            correlation_id=correlation_id,
            schema_version="1.0.0",
            title=body.title,
            subject_pseudonym=body.subject_pseudonym,
            data_classification=body.data_classification,
        )
        .on_conflict_do_nothing(
            index_elements=[CaseRecord.workspace_id, CaseRecord.subject_pseudonym]
        )
        .returning(CaseRecord.id)
    )
    return get_case(db, workspace_id, case_id) if case_id else None


def change_case(db: Session, case: CaseRecord, *, title: str | None, status: str | None) -> None:
    if title is not None:
        case.title = title
    if status is not None:
        case.status = status
    case.version += 1
    db.flush()
