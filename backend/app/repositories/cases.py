from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import delete, or_, select, tuple_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database.case_records import CaseCreation, CaseCreationResponse, CaseMember, CaseRecord
from app.database.models import User, WorkspaceMember, utcnow
from app.schemas.cases import CaseCreate


def list_cases(
    db: Session,
    workspace_id: UUID,
    limit: int,
    before: tuple[datetime, UUID] | None,
    *,
    include_archived: bool,
    search: str | None = None,
    status: str | None = None,
) -> list[CaseRecord]:
    query = select(CaseRecord).where(
        CaseRecord.workspace_id == workspace_id, CaseRecord.erasure_requested_at.is_(None)
    )
    if status:
        query = query.where(CaseRecord.status == status)
    elif not include_archived:
        query = query.where(CaseRecord.status != "ARCHIVED")
    if search:
        query = query.where(
            or_(
                CaseRecord.title.icontains(search, autoescape=True),
                CaseRecord.subject_pseudonym.icontains(search, autoescape=True),
            )
        )
    if before is not None:
        query = query.where(tuple_(CaseRecord.created_at, CaseRecord.id) < before)
    query = query.order_by(CaseRecord.created_at.desc(), CaseRecord.id.desc()).limit(limit)
    return list(db.scalars(query))


def get_case(
    db: Session, workspace_id: UUID, case_id: UUID, *, include_erasure: bool = False
) -> CaseRecord | None:
    query = select(CaseRecord).where(
        CaseRecord.workspace_id == workspace_id, CaseRecord.id == case_id
    )
    if not include_erasure:
        query = query.where(CaseRecord.erasure_requested_at.is_(None))
    return db.scalar(query)


def reserve_creation(
    db: Session, workspace_id: UUID, user_id: UUID, key: str, digest: str
) -> CaseCreation:
    now = utcnow()
    values = {
        "request_digest": digest,
        "expires_at": now + timedelta(hours=24),
        "has_response": False,
    }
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


def creation_response(db: Session, creation: CaseCreation) -> dict[str, Any] | None:
    row = db.get(
        CaseCreationResponse,
        (creation.workspace_id, creation.user_id, creation.key, creation.expires_at),
    )
    return row.response if row is not None else None


def save_creation_response(
    db: Session,
    creation: CaseCreation,
    case_id: UUID,
    response: dict[str, Any],
) -> None:
    db.add(
        CaseCreationResponse(
            workspace_id=creation.workspace_id,
            user_id=creation.user_id,
            key=creation.key,
            expires_at=creation.expires_at,
            case_id=case_id,
            response=response,
        )
    )
    creation.has_response = True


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


def access_members(db: Session, workspace_id: UUID, case_id: UUID) -> list[UUID]:
    return list(
        db.scalars(
            select(CaseMember.user_id)
            .where(CaseMember.workspace_id == workspace_id, CaseMember.case_id == case_id)
            .order_by(CaseMember.user_id)
        )
    )


def assigned_cases(
    db: Session, workspace_id: UUID, user_id: UUID, case_ids: list[UUID]
) -> set[UUID]:
    return set(
        db.scalars(
            select(CaseMember.case_id).where(
                CaseMember.workspace_id == workspace_id,
                CaseMember.user_id == user_id,
                CaseMember.case_id.in_(case_ids),
            )
        )
    )


def active_users(db: Session, workspace_id: UUID, user_ids: list[UUID]) -> set[UUID]:
    return set(
        db.scalars(
            select(WorkspaceMember.user_id)
            .join(User, User.id == WorkspaceMember.user_id)
            .where(
                WorkspaceMember.workspace_id == workspace_id,
                WorkspaceMember.status == "ACTIVE",
                User.status == "ACTIVE",
                WorkspaceMember.user_id.in_(user_ids),
            )
        )
    )


def replace_access(db: Session, case: CaseRecord, restricted: bool, user_ids: list[UUID]) -> None:
    previous = set(access_members(db, case.workspace_id, case.id))
    wanted = set(user_ids)
    for user_id in sorted(wanted - previous):
        db.add(CaseMember(workspace_id=case.workspace_id, case_id=case.id, user_id=user_id))
    db.flush()
    case.restricted = restricted
    case.version += 1
    db.flush()
    db.execute(
        delete(CaseMember).where(
            CaseMember.workspace_id == case.workspace_id,
            CaseMember.case_id == case.id,
            CaseMember.user_id.in_(previous - wanted),
        )
    )
