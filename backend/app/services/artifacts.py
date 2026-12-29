import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, timedelta
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app import __version__
from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.core.policies.pagination import decode_cursor, encode_cursor
from app.core.telemetry.logging import correlation_id_var
from app.database.artifact_records import ArtifactRecord
from app.database.case_records import CaseRecord
from app.database.models import utcnow
from app.repositories import artifacts as repository
from app.repositories.audit import record_event
from app.repositories.case_locks import case_storage_session
from app.repositories.membership import lock_workspace_access
from app.schemas.artifacts import ArtifactPage, ArtifactUpload
from app.services.artifact_scanner import ScanVerdict, scan_file
from app.services.cases import (
    CASE_ADMINISTRATORS,
    EDITORS,
    record_access_overrides,
    require_visible_case,
    scope_case_workspace,
)
from app.services.identity import AuthenticatedSession
from app.services.object_storage import ObjectBody, ObjectStorage
from vaidya_contracts import parse
from vaidya_contracts.models import Artifact, ErrorCode

logger = logging.getLogger(__name__)


def _view(row: ArtifactRecord) -> Artifact:
    return parse(
        Artifact,
        {
            "schema_version": "1.0.0",
            "id": str(row.id),
            "workspace_id": str(row.workspace_id),
            "case_id": str(row.case_id),
            "execution_id": None,
            "correlation_id": str(row.correlation_id),
            "created_at": row.created_at.astimezone(UTC).isoformat(),
            "provenance": {
                "produced_by": "platform",
                "producer_version": __version__,
                "source_artifact_ids": [],
                "parent_ids": [],
                "notes": None,
            },
            "kind": row.kind,
            "modality": row.modality,
            "filename": row.filename,
            "media_type": row.media_type,
            "size_bytes": row.size_bytes,
            "sha256": row.sha256,
            "storage_key": str(row.id),
            "data_classification": row.data_classification,
            "validation_status": row.validation_status,
            "rejection_error": row.rejection_error,
        },
    )


def _event(db: Session, actor: UUID, row: ArtifactRecord, action: str) -> None:
    record_event(
        db,
        action=f"artifact.{action}",
        resource_type="artifact",
        outcome="SUCCESS",
        user_id=actor,
        workspace_id=row.workspace_id,
        case_id=row.case_id,
        resource_id=row.id,
    )


def _case(
    db: Session,
    actor: UUID,
    workspace: UUID,
    case_id: UUID,
    *,
    uploading: bool = False,
    audit_override: bool = True,
) -> CaseRecord:
    lock_workspace_access(db, workspace, shared=True)
    roles = scope_case_workspace(db, actor, workspace)
    case = require_visible_case(db, actor, workspace, case_id)
    if uploading:
        if not roles.intersection(EDITORS):
            record_event(
                db,
                action="artifact.upload_denied",
                resource_type="case",
                outcome="DENIED",
                user_id=actor,
                workspace_id=workspace,
                case_id=case_id,
                resource_id=case_id,
            )
            db.commit()
            raise AppError(403, ErrorCode.FORBIDDEN, "Your role cannot upload artifacts.")
        if case.status == "ARCHIVED":
            raise AppError(409, ErrorCode.CONFLICT, "Archived cases cannot receive artifacts.")
    if audit_override and roles.intersection(CASE_ADMINISTRATORS):
        record_access_overrides(db, actor, workspace, [case])
    return case


def authorize_upload(db: Session, actor: UUID, workspace: UUID, case_id: UUID) -> None:
    _case(db, actor, workspace, case_id, uploading=True, audit_override=False)
    db.rollback()


def list_artifacts(
    db: Session,
    identity: AuthenticatedSession,
    workspace: UUID,
    case_id: UUID,
    limit: int,
    cursor: str | None,
) -> ArtifactPage:
    _case(db, identity.user_id, workspace, case_id)
    scope = b"artifacts:" + workspace.bytes + case_id.bytes
    before = decode_cursor(identity.cursor_key, scope, cursor)
    rows = repository.list_for_case(db, workspace, case_id, limit + 1, before)
    next_cursor = None
    if len(rows) > limit:
        last = rows[limit - 1]
        next_cursor = encode_cursor(identity.cursor_key, scope, (last.created_at, last.id))
    page = ArtifactPage(items=[_view(row) for row in rows[:limit]], next_cursor=next_cursor)
    db.commit()
    return page


def _lookup(
    db: Session, actor: UUID, workspace: UUID, artifact: UUID, *, audit_override: bool = True
) -> ArtifactRecord:
    lock_workspace_access(db, workspace, shared=True)
    roles = scope_case_workspace(db, actor, workspace)
    row = repository.find(db, workspace, artifact)
    if row is None:
        record_event(
            db,
            action="artifact.access_denied",
            resource_type="artifact",
            outcome="DENIED",
            user_id=actor,
            workspace_id=workspace,
            resource_id=artifact,
        )
        db.commit()
        raise AppError(404, ErrorCode.NOT_FOUND, "Artifact not found.")
    if audit_override and roles.intersection(CASE_ADMINISTRATORS):
        case = require_visible_case(db, actor, workspace, row.case_id)
        record_access_overrides(db, actor, workspace, [case])
    return row


def get_artifact(db: Session, actor: UUID, workspace: UUID, artifact: UUID) -> Artifact:
    output = _view(_lookup(db, actor, workspace, artifact))
    db.commit()
    return output


def _reserve(
    db: Session,
    actor: UUID,
    workspace: UUID,
    case_id: UUID,
    key: str,
    upload: ArtifactUpload,
) -> ArtifactRecord:
    classification = _case(db, actor, workspace, case_id, uploading=True).data_classification
    fields = upload.fields
    if fields.data_classification not in (classification, "UNCLASSIFIED"):
        raise AppError(
            422,
            ErrorCode.VALIDATION_FAILED,
            "Artifact classification must match the case or be unclassified.",
        )
    now = utcnow()
    row = repository.find_retry(db, workspace, case_id, actor, key)
    if row is not None and row.created_at > now - timedelta(hours=24):
        if row.erasure_requested_at is not None:
            raise AppError(409, ErrorCode.CONFLICT, "This artifact was requested for erasure.")
        if (row.sha256, row.filename, row.kind, row.modality, row.data_classification) != (
            upload.sha256,
            upload.filename,
            fields.kind,
            fields.modality,
            fields.data_classification,
        ):
            raise AppError(409, ErrorCode.CONFLICT, "This key was used for a different artifact.")
    else:
        if row is not None:
            row.idempotency_key = None
            db.flush()
        correlation = correlation_id_var.get()
        row = ArtifactRecord(
            id=uuid4(),
            workspace_id=workspace,
            case_id=case_id,
            uploaded_by=actor,
            correlation_id=UUID(correlation) if correlation else uuid4(),
            created_at=now,
            kind=fields.kind,
            modality=fields.modality,
            data_classification=fields.data_classification,
            filename=upload.filename,
            media_type=upload.media_type,
            size_bytes=upload.size,
            sha256=upload.sha256,
            idempotency_key=key,
            validation_status="PENDING",
        )
        repository.insert(db, row)
    db.commit()
    return row


def upload_artifact(
    db: Session,
    settings: Settings,
    actor: UUID,
    workspace: UUID,
    case_id: UUID,
    key: str,
    upload: ArtifactUpload,
) -> Artifact:
    with repository.upload_session(db, workspace, case_id, actor, key) as session:
        row = _reserve(session, actor, workspace, case_id, key, upload)
        if row.validation_status != "PENDING":
            return _view(row)
        quarantine, accepted = f"quarantine/{row.id}", f"accepted/{row.id}"
        storage = ObjectStorage(settings)
        try:
            storage.put(quarantine, upload.file, row.size_bytes, row.sha256)
            verdict = scan_file(settings, upload.file)
            accepted_file = (
                verdict == ScanVerdict.CLEAN and row.data_classification != "UNCLASSIFIED"
            )
            if accepted_file:
                storage.promote(quarantine, accepted)

            # Recheck the current membership and case ACL before publishing any result.
            case = _case(session, actor, workspace, case_id, uploading=True, audit_override=False)
            if accepted_file:
                row.validation_status = "ACCEPTED"
            elif verdict == ScanVerdict.REJECTED:
                row.validation_status = "REJECTED"
                row.rejection_error = {
                    "code": "VALIDATION_FAILED",
                    "message": "The malware scanner rejected this artifact.",
                    "retryable": False,
                    "component": "platform.artifact_scan",
                    "details": {},
                    "occurred_at": utcnow().isoformat(),
                }

            _event(session, actor, row, "uploaded")
            if row.validation_status != "PENDING":
                _event(session, actor, row, row.validation_status.lower())
            elif verdict == ScanVerdict.UNAVAILABLE:
                logger.warning(
                    "artifact scan unavailable", extra={"fields": {"artifact_id": str(row.id)}}
                )
            output = _view(row)
            session.commit()
            if row.validation_status == "ACCEPTED" and not case.legal_hold:
                try:
                    storage.delete(quarantine)
                except AppError:
                    logger.warning(
                        "artifact quarantine cleanup pending",
                        extra={"fields": {"artifact_id": str(row.id)}},
                    )
            return output
        finally:
            storage.close()


@contextmanager
def open_download(
    db: Session,
    settings: Settings,
    actor: UUID,
    workspace: UUID,
    artifact: UUID,
) -> Iterator[tuple[ObjectStorage, ObjectBody, Artifact]]:
    case_id = _lookup(db, actor, workspace, artifact, audit_override=False).case_id
    with case_storage_session(db, case_id, shared=True) as locked:
        row = _lookup(locked, actor, workspace, artifact, audit_override=False)
        if row.validation_status != "ACCEPTED":
            raise AppError(409, ErrorCode.CONFLICT, "Only accepted artifacts can be downloaded.")
        view = _view(row)
        locked.commit()
        storage = ObjectStorage(settings)
        try:
            body = storage.open(f"accepted/{artifact}", view.size_bytes, view.sha256)
            try:
                row = _lookup(locked, actor, workspace, artifact)
                _event(locked, actor, row, "downloaded")
                locked.commit()
                yield storage, body, view
            finally:
                body.close()
        finally:
            storage.close()
