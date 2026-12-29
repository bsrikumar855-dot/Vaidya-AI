import asyncio
from collections.abc import AsyncGenerator, Iterator
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import ValidationError
from starlette.datastructures import UploadFile
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.requests import ClientDisconnect

from app.api.dependencies import request_settings
from app.api.v1.workspaces import Database, Identity, WriteIdentity
from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.schemas.artifacts import MAX_UPLOAD_BYTES, ArtifactPage, UploadFields
from app.services import artifacts, erasure
from app.services.artifact_validation import inspect_upload, too_large, unsupported
from app.services.object_storage import ObjectBody, ObjectStorage
from vaidya_contracts.models import Artifact, ErrorCode

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Artifacts"])
AppSettings = Annotated[Settings, Depends(request_settings)]
UPLOAD_FIELDS = frozenset({"file", "kind", "modality", "data_classification"})


async def _bounded_chunks(request: Request) -> AsyncGenerator[bytes, None]:
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_UPLOAD_BYTES:
            raise too_large()
        yield chunk


@router.get("/cases/{case_id}/artifacts", operation_id="listArtifacts")
def list_artifacts(
    workspace_id: UUID,
    case_id: UUID,
    db: Database,
    identity: Identity,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    cursor: Annotated[str | None, Query(min_length=1, max_length=256)] = None,
) -> ArtifactPage:
    return artifacts.list_artifacts(db, identity, workspace_id, case_id, limit, cursor)


@router.post(
    "/cases/{case_id}/artifacts",
    status_code=201,
    operation_id="uploadArtifact",
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": sorted(UPLOAD_FIELDS),
                        "properties": {
                            "file": {"type": "string", "format": "binary"},
                            "kind": {"type": "string"},
                            "modality": {"type": "string"},
                            "data_classification": {"type": "string"},
                        },
                    },
                }
            },
        }
    },
)
async def upload_artifact(
    request: Request,
    workspace_id: UUID,
    case_id: UUID,
    db: Database,
    identity: WriteIdentity,
    settings: AppSettings,
    idempotency_key: Annotated[str, Header(min_length=8, max_length=128)],
) -> Artifact:
    await run_in_threadpool(artifacts.authorize_upload, db, identity.user_id, workspace_id, case_id)
    if (
        request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        != "multipart/form-data"
    ):
        raise unsupported()
    content_length = request.headers.get("content-length", "")
    if (
        content_length.isascii()
        and content_length.isdecimal()
        and (len(content_length) > 10 or int(content_length) > MAX_UPLOAD_BYTES)
    ):
        raise too_large()
    try:
        async with asyncio.timeout(90):
            form = await MultiPartParser(
                request.headers,
                _bounded_chunks(request),
                max_files=1,
                max_fields=3,
                max_part_size=128,
            ).parse()
    except (MultiPartException, ClientDisconnect, TimeoutError):
        raise AppError(
            422, ErrorCode.VALIDATION_FAILED, "The multipart upload was incomplete or invalid."
        ) from None

    try:
        file = form.get("file")
        if (
            len(form.multi_items()) != 4
            or form.keys() != UPLOAD_FIELDS
            or not isinstance(file, UploadFile)
        ):
            raise AppError(
                422, ErrorCode.VALIDATION_FAILED, "Provide one file and its artifact fields."
            )
        try:
            fields = UploadFields.model_validate(
                {name: form[name] for name in UPLOAD_FIELDS if name != "file"}
            )
        except ValidationError:
            raise AppError(
                422, ErrorCode.VALIDATION_FAILED, "Choose valid artifact fields."
            ) from None
        upload = await run_in_threadpool(inspect_upload, file.file, file.filename or "", fields)
        return await run_in_threadpool(
            artifacts.upload_artifact,
            db,
            settings,
            identity.user_id,
            workspace_id,
            case_id,
            idempotency_key,
            upload,
        )
    finally:
        await form.close()


@router.get("/artifacts/{artifact_id}", operation_id="getArtifact")
def get_artifact(
    workspace_id: UUID, artifact_id: UUID, db: Database, identity: Identity
) -> Artifact:
    return artifacts.get_artifact(db, identity.user_id, workspace_id, artifact_id)


@router.delete("/artifacts/{artifact_id}", status_code=202, operation_id="deleteArtifact")
def delete_artifact(
    workspace_id: UUID, artifact_id: UUID, db: Database, identity: WriteIdentity
) -> Response:
    erasure.request_artifact_erasure(db, identity.user_id, workspace_id, artifact_id)
    return Response(status_code=202, headers={"X-Retention-Notice": erasure.BACKUP_NOTICE})


def download_source(
    workspace_id: UUID,
    artifact_id: UUID,
    db: Database,
    identity: Identity,
    settings: AppSettings,
) -> Iterator[tuple[ObjectStorage, ObjectBody, Artifact]]:
    with artifacts.open_download(
        db, settings, identity.user_id, workspace_id, artifact_id
    ) as source:
        yield source


@router.get(
    "/artifacts/{artifact_id}/content",
    operation_id="downloadArtifact",
    response_class=StreamingResponse,
    responses={
        200: {
            "description": "Artifact attachment",
            "content": {
                "application/octet-stream": {"schema": {"type": "string", "format": "binary"}}
            },
        }
    },
)
def download_artifact(
    source: Annotated[tuple[ObjectStorage, ObjectBody, Artifact], Depends(download_source)],
) -> StreamingResponse:
    storage, body, artifact = source
    return StreamingResponse(
        storage.chunks(body),
        media_type="application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"',
            "Content-Length": str(artifact.size_bytes),
            "Cache-Control": "private, no-store",
        },
    )
