import os
from collections.abc import Callable
from hashlib import sha256
from io import BytesIO
from uuid import UUID

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.api.v1 import artifacts as artifact_router
from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.database import ArtifactRecord, AuditEvent, WorkspaceMember, set_tenant_context
from app.main import create_app
from app.schemas.artifacts import UploadFields
from app.services.artifact_scanner import ScanVerdict, scan_file
from app.services.artifact_validation import inspect_upload
from app.services.object_storage import ObjectStorage, verify_round_trip
from app.services.quarantine_cleanup import reconcile_quarantine
from backend.tests.test_workspaces import client_as as client_as
from backend.tests.test_workspaces import empty as empty
from backend.tests.test_workspaces import engine as engine
from backend.tests.test_workspaces import needs_database
from backend.tests.test_workspaces import tenants as tenants

PDF = b"%PDF-1.7\n% Vaidya synthetic fixture\n%%EOF\n"
MARKED_PDF = b"%PDF-1.7\n% VAIDYA-BENIGN-ARTIFACT-SCAN-FIXTURE\n%%EOF\n"
FIELDS = {"kind": "CLINICAL_DOCUMENT", "modality": "DOCUMENT", "data_classification": "SYNTHETIC"}
ARTIFACT_KEY = {"Idempotency-Key": "artifact-integration-key"}
TEST_S3_URL = os.getenv("TEST_S3_ENDPOINT_URL")
TEST_CLAMD_HOST = os.getenv("TEST_CLAMD_HOST")
requires_s3 = pytest.mark.skipif(not TEST_S3_URL, reason="Requires a disposable private S3 bucket")
requires_clamd = pytest.mark.skipif(
    not TEST_CLAMD_HOST, reason="Requires a daemon with the benign fixture signature"
)


def storage_settings(*, scanner: bool) -> Settings:
    return Settings(
        app_env="test",
        s3_endpoint_url=TEST_S3_URL,
        s3_bucket=os.getenv("TEST_S3_BUCKET", "vaidya-artifacts"),
        s3_access_key_id=os.getenv("TEST_S3_ACCESS_KEY_ID"),
        s3_secret_access_key=os.getenv("TEST_S3_SECRET_ACCESS_KEY"),
        clamd_host=TEST_CLAMD_HOST if scanner else None,
        clamd_port=int(os.getenv("TEST_CLAMD_PORT", "3310")),
    )


def _case(api: TestClient, workspace: UUID) -> tuple[str, str]:
    root = f"/api/v1/workspaces/{workspace}"
    response = api.post(
        f"{root}/cases",
        headers={"Idempotency-Key": "test-artifact-case"},
        json={
            "title": "Synthetic artifact case",
            "subject_pseudonym": "ART-001",
            "data_classification": "SYNTHETIC",
        },
    )
    assert response.status_code == 201, response.text
    return f"{root}/cases/{response.json()['id']}", response.headers["etag"]


def _upload(
    api: TestClient,
    case: str,
    data: bytes = PDF,
    *,
    headers: dict[str, str] = ARTIFACT_KEY,
    fields: dict[str, str] = FIELDS,
) -> httpx.Response:
    return api.post(
        f"{case}/artifacts",
        headers=headers,
        data=fields,
        files={"file": ("../specimen.html", data, "text/html")},
    )


def test_content_detection_hash_and_sanitized_filename() -> None:
    fields = UploadFields.model_validate(FIELDS)
    file = BytesIO(PDF)
    result = inspect_upload(file, r"..\discard\sample.html", fields)
    assert result.media_type == "application/pdf"
    assert result.filename == "sample.pdf"
    assert result.sha256 == sha256(PDF).hexdigest()
    assert file.tell() == 0
    with pytest.raises(AppError) as failure:
        inspect_upload(BytesIO(b"<html>not a PDF</html>"), "forged.pdf", fields)
    assert failure.value.status == 415
    with pytest.raises(AppError) as failure:
        inspect_upload(BytesIO(b"%PDF-1.7\ntruncated"), "broken.pdf", fields)
    assert failure.value.status == 415


def test_scanner_configuration_fails_closed() -> None:
    assert scan_file(Settings(app_env="test"), BytesIO(PDF)) is ScanVerdict.UNAVAILABLE


@pytest.mark.integration
@requires_s3
def test_storage_round_trip_and_authenticated_bucket() -> None:
    settings = storage_settings(scanner=False)
    verify_round_trip(settings)
    assert (
        httpx.get(f"{settings.s3_endpoint_url}/{settings.s3_bucket}", timeout=5).status_code == 403
    )
    bad_credentials = settings.model_copy(
        update={"s3_access_key_id": SecretStr("invalid-artifact-fixture")}
    )
    storage = ObjectStorage(bad_credentials)
    try:
        with pytest.raises(AppError) as failure:
            storage.check()
        assert failure.value.status == 503
    finally:
        storage.close()
    for config, expected in ((settings, "ok"), (bad_credentials, "failed")):
        response = TestClient(create_app(config)).get("/api/v1/health/ready")
        check = next(item for item in response.json()["checks"] if item["name"] == "object_storage")
        assert check["status"] == expected
        assert check["required"] is True


@pytest.mark.integration
@needs_database
def test_upload_validation_and_authorization_without_storage(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    owner, other = client_as(tenants["user_a"]), client_as(tenants["user_b"])
    workspace = tenants["ws_a"]
    case, etag = _case(owner, workspace)
    assert _upload(other, case).status_code == 404
    assert _upload(owner, case, b"html").status_code == 415
    assert _upload(owner, case, b"").status_code == 422
    assert (
        owner.post(f"{case}/artifacts", headers=ARTIFACT_KEY, content=b"x" * 500).status_code == 415
    )
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace, user_id=tenants["user_b"], roles=["viewer"], status="ACTIVE"
            )
        )
    assert _upload(other, case).status_code == 403
    assert (
        owner.put(
            f"{case}/access", headers={"If-Match": etag}, json={"restricted": True, "user_ids": []}
        ).status_code
        == 200
    )
    assert other.get(f"{case}/artifacts").status_code == 404
    monkeypatch.setattr(artifact_router, "MAX_UPLOAD_BYTES", 128)
    assert _upload(owner, case).status_code == 413
    chunked = owner.post(
        f"{case}/artifacts",
        headers={
            **ARTIFACT_KEY,
            "Content-Type": "multipart/form-data; boundary=fixture",
        },
        content=iter([b"--fixture\r\n", b"x" * 200]),
    )
    assert chunked.status_code == 413, chunked.text


@pytest.mark.integration
@needs_database
@requires_s3
@requires_clamd
def test_quarantine_retry_and_revoked_case_access(
    client_as: Callable[[UUID | None], TestClient],
    engine: Engine,
    tenants: dict[str, UUID],
) -> None:
    actor = tenants["user_b"]
    workspace = tenants["ws_a"]
    owner, researcher = client_as(tenants["user_a"]), client_as(actor)
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace, user_id=actor, roles=["researcher"], status="ACTIVE"
            )
        )
    case, etag = _case(owner, workspace)
    assert (
        owner.put(
            f"{case}/access",
            headers={"If-Match": etag},
            json={"restricted": True, "user_ids": [str(actor)]},
        ).status_code
        == 200
    )
    researcher.app.state.settings = storage_settings(scanner=False)
    pending = _upload(researcher, case)
    assert pending.status_code == 201, pending.text
    artifact_id = pending.json()["id"]
    item = f"/api/v1/workspaces/{workspace}/artifacts/{artifact_id}"
    assert pending.json()["validation_status"] == "PENDING"
    assert pending.json()["storage_key"] == artifact_id
    assert researcher.get(f"{item}/content").status_code == 409
    researcher.app.state.settings = storage_settings(scanner=True)
    accepted = _upload(researcher, case)
    assert accepted.status_code == 201, accepted.text
    assert accepted.json()["validation_status"] == "ACCEPTED"
    assert accepted.json()["id"] == artifact_id
    assert accepted.json()["filename"] == "specimen.pdf"
    assert researcher.get(item).json() == accepted.json()
    assert _upload(researcher, case, MARKED_PDF).status_code == 409
    assert len(researcher.get(f"{case}/artifacts").json()["items"]) == 1
    downloaded = researcher.get(f"{item}/content")
    assert downloaded.status_code == 200, downloaded.text
    assert downloaded.content == PDF
    assert downloaded.headers["content-disposition"] == 'attachment; filename="specimen.pdf"'
    assert downloaded.headers["x-content-type-options"] == "nosniff"
    assert downloaded.headers["cache-control"] == "private, no-store"
    assert (
        client_as(tenants["user_a"])
        .get(item.replace(str(workspace), str(tenants["ws_b"])))
        .status_code
        == 404
    )

    configured = owner.get(f"{case}/access")
    assert (
        owner.put(
            f"{case}/access",
            headers={"If-Match": configured.headers["etag"]},
            json={"restricted": True, "user_ids": []},
        ).status_code
        == 200
    )
    assert researcher.get(f"{case}/artifacts").status_code == 404
    assert researcher.get(item).status_code == 404
    assert researcher.get(f"{item}/content").status_code == 404
    assert _upload(researcher, case).status_code == 404
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE vaidya_app"))
        set_tenant_context(connection, user_id=actor, workspace_id=workspace)
        assert (
            connection.scalar(
                select(ArtifactRecord.id).where(ArtifactRecord.id == UUID(artifact_id))
            )
            is None
        )
    owner.app.state.settings = storage_settings(scanner=True)
    assert owner.get(f"{item}/content").content == PDF
    with Session(engine) as db:
        events = db.scalars(select(AuditEvent).where(AuditEvent.resource_id == artifact_id)).all()
        assert {event.action for event in events} >= {
            "artifact.accepted",
            "artifact.access_denied",
            "artifact.downloaded",
        }
        assert all(event.event_metadata == {} for event in events)


@pytest.mark.integration
@needs_database
@requires_s3
@requires_clamd
def test_scan_rejection_and_unclassified_quarantine(
    client_as: Callable[[UUID | None], TestClient],
    tenants: dict[str, UUID],
) -> None:
    owner = client_as(tenants["user_a"])
    owner.app.state.settings = storage_settings(scanner=True)
    workspace = tenants["ws_a"]
    case, _ = _case(owner, workspace)
    rejected = _upload(owner, case, MARKED_PDF)
    assert rejected.status_code == 201, rejected.text
    assert rejected.json()["validation_status"] == "REJECTED"
    assert rejected.json()["rejection_error"]["code"] == "VALIDATION_FAILED"
    held = _upload(
        owner,
        case,
        headers={"Idempotency-Key": "artifact-hold-key"},
        fields={**FIELDS, "data_classification": "UNCLASSIFIED"},
    )
    assert held.status_code == 201, held.text
    assert held.json()["validation_status"] == "PENDING"
    for artifact in (rejected, held):
        url = f"/api/v1/workspaces/{workspace}/artifacts/{artifact.json()['id']}/content"
        assert owner.get(url).status_code == 409


@pytest.mark.integration
@needs_database
@requires_s3
@requires_clamd
def test_quarantine_cleanup_preserves_pending_and_requires_a_verified_copy(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    owner = client_as(tenants["user_a"])
    settings = storage_settings(scanner=True)
    owner.app.state.settings = settings
    case, etag = _case(owner, tenants["ws_a"])
    assert (
        owner.put(
            f"{case}/access",
            headers={"If-Match": etag},
            json={"restricted": True, "user_ids": []},
        ).status_code
        == 200
    )
    accepted = _upload(owner, case)
    assert accepted.status_code == 201, accepted.text
    artifact = UUID(accepted.json()["id"])
    pending = _upload(
        owner,
        case,
        headers={"Idempotency-Key": "artifact-cleanup-pending"},
        fields={**FIELDS, "data_classification": "UNCLASSIFIED"},
    )
    assert pending.status_code == 201, pending.text
    assert pending.json()["validation_status"] == "PENDING"
    pending_key = f"quarantine/{pending.json()['id']}"
    quarantine_key, accepted_key = f"quarantine/{artifact}", f"accepted/{artifact}"
    digest = sha256(PDF).hexdigest()

    # The operating role can see cleanup metadata for accepted items in a restricted
    # case. It cannot read filenames or publish a validation verdict.
    with pytest.raises(DBAPIError, match="permission denied"), engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE vaidya_quarantine_cleanup"))
        connection.execute(select(ArtifactRecord.filename))
    with pytest.raises(DBAPIError, match="permission denied"), engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE vaidya_quarantine_cleanup"))
        connection.execute(update(ArtifactRecord).values(validation_status="ACCEPTED"))

    storage = ObjectStorage(settings)
    try:
        # Recreate the failure state left by a failed cleanup after acceptance.
        storage.put(quarantine_key, BytesIO(PDF), len(PDF), digest)
        with Session(engine) as db:
            dry_run = reconcile_quarantine(db, settings)
            assert (dry_run.selected, dry_run.confirmed) == (1, 0)

            storage.put(accepted_key, BytesIO(b"x" * len(PDF)), len(PDF), digest)
            retry = reconcile_quarantine(db, settings, apply=True)
            assert (retry.confirmed, retry.retry_needed) == (0, 1)
            assert b"".join(storage.chunks(storage.open(quarantine_key, len(PDF), digest))) == PDF

            storage.put(accepted_key, BytesIO(PDF), len(PDF), digest)
            done = reconcile_quarantine(db, settings, apply=True)
            assert (done.selected, done.confirmed, done.retry_needed) == (1, 1, 0)
            assert reconcile_quarantine(db, settings, apply=True).selected == 0

        with pytest.raises(AppError) as missing:
            storage.open(quarantine_key, len(PDF), digest)
        assert missing.value.status == 503
        assert b"".join(storage.chunks(storage.open(pending_key, len(PDF), digest))) == PDF
        url = f"/api/v1/workspaces/{tenants['ws_a']}/artifacts/{artifact}/content"
        assert owner.get(url).content == PDF
    finally:
        for key in (quarantine_key, accepted_key, pending_key):
            storage.delete(key)
        storage.close()
