import os
from collections.abc import Iterator
from datetime import timedelta
from hashlib import sha256
from io import BytesIO
from uuid import uuid4

import pytest
from alembic import command
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.database import User, Workspace, WorkspaceMember, build_engine
from app.database.artifact_records import ArtifactRecord
from app.database.case_records import CaseRecord
from app.database.models import utcnow
from app.services.object_storage import ObjectStorage
from app.services.retention import run_sweep
from app.services.retention_replay import ReplayConflict, stage_replay
from backend.tests.test_artifacts import PDF, requires_s3, storage_settings
from backend.tests.test_migrations import alembic_config, needs_database
from backend.tests.test_migrations import empty as empty
from backend.tests.test_migrations import engine as engine

RESTORE_URL = os.getenv("TEST_RESTORE_DATABASE_URL")


@pytest.fixture
def restored(engine: Engine, monkeypatch: pytest.MonkeyPatch) -> Iterator[Engine]:
    assert RESTORE_URL
    restore_engine = build_engine(RESTORE_URL)
    assert engine.url.database != restore_engine.url.database
    with restore_engine.begin() as connection:
        connection.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public"))
        connection.execute(text("GRANT USAGE ON SCHEMA public TO PUBLIC"))
    with monkeypatch.context() as env:
        env.setenv("DATABASE_URL", RESTORE_URL)
        command.upgrade(alembic_config(), "head")
    try:
        yield restore_engine
    finally:
        restore_engine.dispose()


@pytest.mark.integration
@needs_database
@requires_s3
@pytest.mark.skipif(not RESTORE_URL, reason="Requires a second disposable PostgreSQL database")
def test_replay_restored_bytes_and_holds(engine: Engine, restored: Engine) -> None:
    user, workspace, case, held_case, artifact, held_artifact = [uuid4() for _ in range(6)]
    digest = sha256(PDF).hexdigest()
    requested = utcnow() - timedelta(days=1)
    for db_engine in (engine, restored):
        latest = db_engine is engine
        with Session(db_engine) as db, db.begin():
            db.add(
                User(id=user, oidc_subject="retention-drill", oidc_issuer="https://test.invalid")
            )
            db.flush()
            db.add(Workspace(id=workspace, name="Retention drill", created_by=user))
            db.flush()
            db.add(WorkspaceMember(workspace_id=workspace, user_id=user, roles=["owner"]))
            db.flush()
            for case_id, held in ((case, False), (held_case, True)):
                db.add(
                    CaseRecord(
                        id=case_id,
                        workspace_id=workspace,
                        created_by=user,
                        correlation_id=uuid4(),
                        title="Restored case",
                        subject_pseudonym=str(case_id),
                        data_classification="SYNTHETIC",
                        schema_version="1.0.0",
                        legal_hold=latest and held,
                        erasure_requested_at=requested if latest else None,
                        erased_at=requested if latest and not held else None,
                    )
                )
            db.flush()
            for case_id, artifact_id in ((case, artifact), (held_case, held_artifact)):
                db.add(
                    ArtifactRecord(
                        id=artifact_id,
                        workspace_id=workspace,
                        case_id=case_id,
                        uploaded_by=user,
                        correlation_id=uuid4(),
                        kind="CLINICAL_DOCUMENT",
                        modality="DOCUMENT",
                        filename="restored.pdf",
                        media_type="application/pdf",
                        size_bytes=len(PDF),
                        sha256=digest,
                        data_classification="SYNTHETIC",
                        validation_status="ACCEPTED",
                    )
                )

    settings = storage_settings(scanner=False)
    storage = ObjectStorage(settings)
    key, held_key = f"accepted/{artifact}", f"accepted/{held_artifact}"
    try:
        for object_key in (key, held_key):
            storage.put(object_key, BytesIO(PDF), len(PDF), digest)
        with Session(engine) as source, Session(restored) as target:
            with Session(engine) as wrong_target, pytest.raises(ReplayConflict, match="different"):
                stage_replay(source, wrong_target, settings, workspace)
            preview = stage_replay(source, target, settings, workspace)
            assert (preview.cases_queued, preview.artifacts_queued, preview.case_holds) == (2, 2, 1)
            with target.begin():
                assert target.get(CaseRecord, case).erasure_requested_at is None
            assert stage_replay(source, target, settings, workspace, apply=True) == preview
            outcome = run_sweep(target, settings, workspace, limit=1)
            assert outcome.drained
            assert (outcome.artifacts_erased, outcome.cases_erased) == (1, 1)
            assert not storage.has_artifact_history(key)
            assert storage.has_artifact_history(held_key)
            with target.begin():
                assert target.get(CaseRecord, case).erased_at is not None
                held_row = target.get(CaseRecord, held_case)
                assert held_row.legal_hold and held_row.erased_at is None
            assert stage_replay(source, target, settings, workspace, apply=True) == preview
            assert run_sweep(target, settings, workspace).drained
    finally:
        storage.delete(key)
        storage.delete(held_key)
        storage.close()
