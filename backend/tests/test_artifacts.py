import os
from collections.abc import Callable
from datetime import timedelta
from hashlib import sha256
from io import BytesIO
from uuid import UUID

import httpx
import pytest
from botocore.stub import Stubber
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import Engine, select, text, update
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.api.v1 import artifacts as artifact_router
from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.database import ArtifactRecord, AuditEvent, WorkspaceMember, set_tenant_context
from app.database.case_records import CaseCreationResponse, CaseMember, CaseRecord
from app.database.models import utcnow
from app.main import create_app
from app.repositories.case_locks import case_storage_session
from app.schemas.artifacts import UploadFields
from app.services.artifact_scanner import ScanVerdict, scan_file
from app.services.artifact_validation import inspect_upload
from app.services.object_storage import ObjectStorage, verify_round_trip
from app.services.quarantine_cleanup import reconcile_quarantine
from app.services.retention import run_retention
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


@pytest.mark.parametrize("status", ["Enabled", "Suspended"])
def test_erasure_walks_version_pages_and_preserves_neighboring_keys(status: str) -> None:
    settings = Settings(
        app_env="test",
        s3_endpoint_url="http://127.0.0.1:1",
        s3_access_key_id="fixture-key",
        s3_secret_access_key="fixture-signing-value",  # pragma: allowlist secret
    )
    storage = ObjectStorage(settings)
    key = "accepted/artifact"
    listing = {"Bucket": storage.bucket, "Prefix": key}
    object_request = {"Bucket": storage.bucket, "Key": key}
    first = {
        "IsTruncated": True,
        "NextKeyMarker": key,
        "NextVersionIdMarker": "v1",
        "Versions": [{"Key": key, "VersionId": "v1"}],
        "DeleteMarkers": [{"Key": key, "VersionId": "marker"}],
    }
    next_page = {"KeyMarker": key, "VersionIdMarker": "v1"}
    try:
        with Stubber(storage.client) as stub:
            stub.add_response(
                "get_bucket_versioning", {"Status": status}, {"Bucket": storage.bucket}
            )
            stub.add_response("list_object_versions", first, listing)
            stub.add_response(
                "list_object_versions",
                {
                    "Versions": [
                        {"Key": key, "VersionId": "null"},
                        {"Key": key + "-other", "VersionId": "untouched"},
                    ],
                },
                {**listing, **next_page},
            )
            for version in ("v1", "null"):
                stub.add_response("delete_object", {}, {**object_request, "VersionId": version})
            stub.add_response(
                "list_object_versions", {"DeleteMarkers": first["DeleteMarkers"]}, listing
            )
            stub.add_response(
                "list_object_versions", {"DeleteMarkers": first["DeleteMarkers"]}, listing
            )
            stub.add_response("delete_object", {}, {**object_request, "VersionId": "marker"})
            stub.add_response(
                "get_bucket_versioning", {"Status": status}, {"Bucket": storage.bucket}
            )
            stub.add_response("list_object_versions", {}, listing)
            stub.add_response("list_object_versions", {}, listing)
            stub.add_client_error(
                "head_object", "404", http_status_code=404, expected_params=object_request
            )
            storage.erase_artifact_key(key)
            stub.assert_no_pending_responses()
    finally:
        storage.close()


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
@requires_s3
@requires_clamd
def test_case_erasure_queue_holds_and_verified_retry(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    workspace = tenants["ws_a"]
    other_workspace = tenants["ws_b"]
    actor = tenants["user_a"]
    admin_id = tenants["user_b"]
    owner, admin = client_as(actor), client_as(admin_id)
    settings = storage_settings(scanner=True)
    owner.app.state.settings = settings
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace,
                user_id=admin_id,
                roles=["admin"],
                status="ACTIVE",
            )
        )
    case, etag = _case(owner, workspace)
    case_id = UUID(case.rsplit("/", 1)[1])
    assert (
        owner.put(
            f"{case}/access",
            headers={"If-Match": etag},
            json={"restricted": True, "user_ids": [str(actor)]},
        ).status_code
        == 200
    )
    uploaded = _upload(owner, case)
    assert uploaded.status_code == 201 and uploaded.json()["validation_status"] == "ACCEPTED"
    artifact_id = UUID(uploaded.json()["id"])
    item = f"/api/v1/workspaces/{workspace}/artifacts/{artifact_id}"
    assert owner.delete(case.replace(str(workspace), str(other_workspace))).status_code == 404
    assert owner.delete(item.replace(str(workspace), str(other_workspace))).status_code == 404
    assert admin.get(f"{case}/legal-hold").json() is False
    assert admin.put(f"{case}/legal-hold").status_code == 403

    with Session(engine) as db, case_storage_session(db, case_id, shared=True):
        assert owner.delete(case).status_code == 409
        assert owner.put(f"{case}/legal-hold").status_code == 409
    assert owner.put(f"{case}/legal-hold").status_code == 204
    assert admin.get(f"{case}/legal-hold").json() is True
    assert owner.delete(case).status_code == 409
    assert owner.delete(item).status_code == 409
    assert admin.delete(f"{case}/legal-hold").status_code == 403
    assert owner.delete(f"{case}/legal-hold").status_code == 204

    queued = admin.delete(case)
    assert queued.status_code == 202
    assert "backups" in queued.headers["x-retention-notice"]
    assert owner.get(case).status_code == 404
    assert owner.get(f"{case}/artifacts").status_code == 404
    assert owner.get(item).status_code == 404
    assert owner.get(f"{item}/content").status_code == 404
    assert _upload(owner, case).status_code == 404
    root = f"/api/v1/workspaces/{workspace}"
    assert (
        owner.post(
            f"{root}/cases",
            headers={"Idempotency-Key": "test-artifact-case"},
            json={
                "title": "Synthetic artifact case",
                "subject_pseudonym": "ART-001",
                "data_classification": "SYNTHETIC",
            },
        ).status_code
        == 404
    )
    assert owner.get(f"{root}/cases?include_archived=true").json()["items"] == []
    assert owner.put(f"{case}/legal-hold").status_code == 204

    digest = sha256(PDF).hexdigest()
    accepted_key, quarantine_key = f"accepted/{artifact_id}", f"quarantine/{artifact_id}"
    storage = ObjectStorage(settings)
    try:
        storage.put(quarantine_key, BytesIO(PDF), len(PDF), digest)
        with Session(engine) as db:
            assert run_retention(db, settings, workspace, apply=True).artifacts_selected == 0
            assert reconcile_quarantine(db, settings, apply=True).selected == 0
            assert b"".join(storage.chunks(storage.open(accepted_key, len(PDF), digest))) == PDF
            assert owner.delete(f"{case}/legal-hold").status_code == 204
            assert run_retention(db, settings, workspace).artifacts_selected == 1
            assert run_retention(db, settings, other_workspace, apply=True).artifacts_selected == 0

            bad_settings = settings.model_copy(
                update={
                    "s3_secret_access_key": SecretStr("invalid-synthetic-signing-credential"),
                }
            )
            failure = run_retention(db, bad_settings, workspace, apply=True)
            assert (failure.retry_needed, failure.artifacts_erased, failure.cases_erased) == (
                1,
                0,
                0,
            )
            completed = run_retention(db, settings, workspace, apply=True)
            assert (completed.artifacts_erased, completed.cases_erased, completed.retry_needed) == (
                1,
                1,
                0,
            )
            replay = run_retention(db, settings, workspace, apply=True)
            assert (replay.artifacts_selected, replay.cases_selected) == (0, 0)
            case_row = db.get(CaseRecord, case_id)
            artifact_row = db.get(ArtifactRecord, artifact_id)
            assert case_row is not None and case_row.erased_at is not None
            assert case_row.title == "Erased case" and case_row.subject_pseudonym != "ART-001"
            assert artifact_row is not None and artifact_row.erased_at is not None
            assert artifact_row.filename == "" and artifact_row.sha256 == digest
            assert db.scalar(select(CaseMember).where(CaseMember.case_id == case_id)) is None
            assert (
                db.scalar(
                    select(CaseCreationResponse).where(CaseCreationResponse.case_id == case_id)
                )
                is None
            )
            actions = db.scalars(
                select(AuditEvent.action).where(AuditEvent.case_id == case_id)
            ).all()
            assert actions.count("case.erased") == actions.count("artifact.erased") == 1
            assert actions.count("case.hold_set") == actions.count("case.hold_released") == 2
        for key in (accepted_key, quarantine_key):
            with pytest.raises(AppError):
                storage.open(key, len(PDF), digest)
        assert admin.delete(case).status_code == 202
        assert owner.put(f"{case}/legal-hold").status_code == 409
    finally:
        for key in (accepted_key, quarantine_key):
            storage.delete(key)
        storage.close()


@pytest.mark.integration
@needs_database
@requires_s3
def test_artifact_erasure_roles_and_opt_in_quarantine_expiry(
    client_as: Callable[[UUID | None], TestClient], engine: Engine, tenants: dict[str, UUID]
) -> None:
    workspace = tenants["ws_a"]
    owner, researcher = client_as(tenants["user_a"]), client_as(tenants["user_b"])
    settings = storage_settings(scanner=False)
    owner.app.state.settings = researcher.app.state.settings = settings
    with Session(engine) as db, db.begin():
        db.add(
            WorkspaceMember(
                workspace_id=workspace,
                user_id=tenants["user_b"],
                roles=["researcher"],
                status="ACTIVE",
            )
        )
    case, etag = _case(owner, workspace)
    assert researcher.delete(case).status_code == 403
    own = _upload(researcher, case)
    old = _upload(owner, case)
    recent = _upload(owner, case, headers={"Idempotency-Key": "recent-artifact-key"})
    assert all(upload.status_code == 201 for upload in (own, old, recent))
    own_id, old_id, recent_id = (UUID(upload.json()["id"]) for upload in (own, old, recent))
    root = f"/api/v1/workspaces/{workspace}/artifacts"
    assert researcher.delete(f"{root}/{old_id}").status_code == 403
    restricted = owner.put(
        f"{case}/access", headers={"If-Match": etag}, json={"restricted": True, "user_ids": []}
    )
    assert restricted.status_code == 200
    assert researcher.delete(f"{root}/{own_id}").status_code == 404
    assert researcher.get(f"{case}/legal-hold").status_code == 404
    assert (
        owner.put(
            f"{case}/access",
            headers={"If-Match": restricted.headers["etag"]},
            json={"restricted": False, "user_ids": []},
        ).status_code
        == 200
    )
    assert researcher.delete(f"{root}/{own_id}").status_code == 202
    assert researcher.get(f"{root}/{own_id}").status_code == 404
    assert researcher.delete(f"{root}/{own_id}").status_code == 202
    assert _upload(researcher, case).status_code == 409
    storage = ObjectStorage(settings)
    try:
        with Session(engine) as db, db.begin():
            db.execute(
                update(ArtifactRecord)
                .where(ArtifactRecord.id == old_id)
                .values(created_at=utcnow() - timedelta(days=8))
            )
        with Session(engine) as db:
            assert run_retention(db, settings, workspace, apply=True).artifacts_erased == 1
            assert _upload(researcher, case).status_code == 409
            assert owner.get(f"{root}/{old_id}").status_code == 200
            assert owner.put(f"{case}/legal-hold").status_code == 204
            assert (
                run_retention(
                    db, settings, workspace, apply=True, quarantine_days=7
                ).artifacts_selected
                == 0
            )
            assert owner.delete(f"{case}/legal-hold").status_code == 204
            assert run_retention(db, settings, workspace, quarantine_days=7).artifacts_selected == 1
            assert owner.get(f"{root}/{old_id}").status_code == 200
            assert (
                run_retention(
                    db, settings, workspace, apply=True, quarantine_days=7
                ).artifacts_erased
                == 1
            )
            assert owner.get(f"{root}/{old_id}").status_code == 404
            assert owner.get(f"{root}/{recent_id}").status_code == 200
            assert owner.get(case).status_code == 200
        digest = sha256(PDF).hexdigest()
        with pytest.raises(AppError):
            storage.open(f"quarantine/{old_id}", len(PDF), digest)
        assert (
            b"".join(storage.chunks(storage.open(f"quarantine/{recent_id}", len(PDF), digest)))
            == PDF
        )
    finally:
        for artifact_id in (own_id, old_id, recent_id):
            storage.delete(f"quarantine/{artifact_id}")
        storage.close()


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
