from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from app.database.artifact_records import ArtifactRecord
from app.database.case_records import CaseRecord


@dataclass(frozen=True)
class CaseVersion:
    held: bool
    requested_at: datetime | None


@dataclass(frozen=True)
class ArtifactVersion:
    case_id: UUID
    requested_at: datetime | None


@dataclass(frozen=True)
class WorkspaceSnapshot:
    cases: dict[UUID, CaseVersion]
    artifacts: dict[UUID, ArtifactVersion]


def scope_restore(db: Session, workspace: UUID) -> None:
    db.execute(text("SET LOCAL ROLE vaidya_restore"))
    db.execute(
        text("SELECT set_config('app.workspace_id', :workspace, true)"),
        {"workspace": str(workspace)},
    )


def begin_read_only(db: Session) -> None:
    db.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"))


def database_address(db: Session) -> tuple[object, ...]:
    return tuple(
        db.execute(text("SELECT current_database(), inet_server_addr(), inet_server_port()")).one()
    )


def snapshot(db: Session, workspace: UUID) -> WorkspaceSnapshot:
    cases = select(CaseRecord.id, CaseRecord.legal_hold, CaseRecord.erasure_requested_at).where(
        CaseRecord.workspace_id == workspace
    )
    artifacts = select(
        ArtifactRecord.id, ArtifactRecord.case_id, ArtifactRecord.erasure_requested_at
    ).where(ArtifactRecord.workspace_id == workspace)
    return WorkspaceSnapshot(
        cases={key: CaseVersion(hold, requested) for key, hold, requested in db.execute(cases)},
        artifacts={
            key: ArtifactVersion(case, requested) for key, case, requested in db.execute(artifacts)
        },
    )


def replay_case(db: Session, workspace: UUID, case: UUID, source: CaseVersion) -> None:
    state: dict[str, object] = {"legal_hold": source.held}
    if source.requested_at is not None:
        state.update(erasure_requested_at=source.requested_at, erased_at=None)
    db.execute(
        update(CaseRecord)
        .where(CaseRecord.workspace_id == workspace, CaseRecord.id == case)
        .values(**state)
    )


def replay_artifact(db: Session, workspace: UUID, artifact: UUID, requested: datetime) -> None:
    db.execute(
        update(ArtifactRecord)
        .where(ArtifactRecord.workspace_id == workspace, ArtifactRecord.id == artifact)
        .values(erasure_requested_at=requested, erased_at=None)
    )
