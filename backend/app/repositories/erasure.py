from datetime import datetime
from uuid import UUID

from sqlalchemy import Select, delete, or_, select, text, update
from sqlalchemy.orm import Session

from app.database.artifact_records import ArtifactRecord
from app.database.case_records import CaseCreationResponse, CaseMember, CaseRecord
from app.database.models import utcnow


def scope_maintenance(db: Session, workspace: UUID) -> None:
    db.execute(text("SET LOCAL ROLE vaidya_erasure"))
    db.execute(
        text("SELECT set_config('app.workspace_id', :workspace, true)"),
        {"workspace": str(workspace)},
    )


def _eligible_artifacts(workspace: UUID, cutoff: datetime | None) -> Select[UUID, UUID]:
    due = or_(
        ArtifactRecord.erasure_requested_at.is_not(None),
        CaseRecord.erasure_requested_at.is_not(None),
    )
    if cutoff is not None:
        due = or_(
            due,
            ArtifactRecord.validation_status.in_(("PENDING", "REJECTED"))
            & (ArtifactRecord.created_at <= cutoff),
        )
    return (
        select(ArtifactRecord.id, ArtifactRecord.case_id)
        .join(
            CaseRecord,
            (CaseRecord.id == ArtifactRecord.case_id)
            & (CaseRecord.workspace_id == ArtifactRecord.workspace_id),
        )
        .where(
            ArtifactRecord.workspace_id == workspace,
            ArtifactRecord.erased_at.is_(None),
            CaseRecord.legal_hold.is_(False),
            due,
        )
    )


def artifact_batch(
    db: Session, workspace: UUID, cutoff: datetime | None, limit: int, after: UUID | None
) -> list[tuple[UUID, UUID]]:
    query = _eligible_artifacts(workspace, cutoff)
    if after is not None:
        query = query.where(ArtifactRecord.id > after)
    return [
        (artifact, case)
        for artifact, case in db.execute(query.order_by(ArtifactRecord.id).limit(limit))
    ]


def mark_artifact_requested(
    db: Session, workspace: UUID, artifact: UUID, cutoff: datetime | None
) -> bool | None:
    if (
        db.execute(
            _eligible_artifacts(workspace, cutoff).where(ArtifactRecord.id == artifact)
        ).first()
        is None
    ):
        return None
    return (
        db.scalar(
            update(ArtifactRecord)
            .where(
                ArtifactRecord.workspace_id == workspace,
                ArtifactRecord.id == artifact,
                ArtifactRecord.erasure_requested_at.is_(None),
            )
            .values(erasure_requested_at=utcnow())
            .returning(ArtifactRecord.id)
        )
        is not None
    )


def finish_artifact(db: Session, workspace: UUID, artifact: UUID) -> None:
    db.execute(
        update(ArtifactRecord)
        .where(ArtifactRecord.workspace_id == workspace, ArtifactRecord.id == artifact)
        .values(erased_at=utcnow(), filename="")
    )


def _ready_cases(workspace: UUID) -> Select[UUID]:
    unfinished = (
        select(ArtifactRecord.id)
        .where(
            ArtifactRecord.workspace_id == CaseRecord.workspace_id,
            ArtifactRecord.case_id == CaseRecord.id,
            ArtifactRecord.erased_at.is_(None),
        )
        .exists()
    )
    return select(CaseRecord.id).where(
        CaseRecord.workspace_id == workspace,
        CaseRecord.erasure_requested_at.is_not(None),
        CaseRecord.erased_at.is_(None),
        CaseRecord.legal_hold.is_(False),
        ~unfinished,
    )


def case_batch(db: Session, workspace: UUID, limit: int) -> list[UUID]:
    return list(db.scalars(_ready_cases(workspace).order_by(CaseRecord.id).limit(limit)))


def finish_case(db: Session, workspace: UUID, case_id: UUID) -> bool:
    if db.scalar(_ready_cases(workspace).where(CaseRecord.id == case_id)) is None:
        return False
    db.execute(
        delete(CaseCreationResponse).where(
            CaseCreationResponse.workspace_id == workspace,
            CaseCreationResponse.case_id == case_id,
        )
    )
    db.execute(
        delete(CaseMember).where(
            CaseMember.workspace_id == workspace,
            CaseMember.case_id == case_id,
        )
    )
    db.execute(
        update(CaseRecord)
        .where(CaseRecord.workspace_id == workspace, CaseRecord.id == case_id)
        .values(
            erased_at=utcnow(),
            status="ARCHIVED",
            title="Erased case",
            subject_pseudonym=f"erased:{case_id}",
        )
    )
    return True
