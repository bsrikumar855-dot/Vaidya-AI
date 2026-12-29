import re
import unicodedata
from hashlib import sha256
from typing import BinaryIO

from app.core.exceptions.errors import AppError
from app.schemas.artifacts import (
    MAX_ARTIFACT_BYTES,
    MAX_DOCUMENT_BYTES,
    ArtifactUpload,
    UploadFields,
)
from vaidya_contracts.models import ArtifactKind, ErrorCode, Modality

IMAGE_MODALITIES = frozenset(
    {
        Modality.XRAY,
        Modality.CT,
        Modality.MRI,
        Modality.DERMATOLOGY,
        Modality.PATHOLOGY,
        Modality.OTHER,
    }
)


def too_large() -> AppError:
    return AppError(413, ErrorCode.PAYLOAD_TOO_LARGE, "The artifact exceeds the upload limit.")


def unsupported() -> AppError:
    return AppError(
        415,
        ErrorCode.UNSUPPORTED_MEDIA_TYPE,
        "Upload a PDF document or a PNG or JPEG image with matching artifact fields.",
    )


def inspect_upload(file: BinaryIO, original: str, fields: UploadFields) -> ArtifactUpload:
    file.seek(0, 2)
    size = file.tell()
    limit = (
        MAX_DOCUMENT_BYTES if fields.kind == ArtifactKind.CLINICAL_DOCUMENT else MAX_ARTIFACT_BYTES
    )
    if size > limit:
        raise too_large()
    if not size:
        raise AppError(422, ErrorCode.VALIDATION_FAILED, "Choose a nonempty file.")
    file.seek(0)
    prefix = file.read(64)
    file.seek(max(0, size - 2048))
    tail = file.read()
    if (
        fields.kind == ArtifactKind.CLINICAL_DOCUMENT
        and fields.modality == Modality.DOCUMENT
        and re.match(rb"%PDF-(?:1\.[0-7]|2\.0)[\r\n]", prefix)
        and tail.rstrip().endswith(b"%%EOF")
    ):
        media, extension = "application/pdf", "pdf"
    elif fields.kind == ArtifactKind.MEDICAL_IMAGE and fields.modality in IMAGE_MODALITIES:
        if prefix.startswith(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR") and tail.endswith(
            b"\0\0\0\0IEND\xaeB`\x82"
        ):
            media, extension = "image/png", "png"
        elif prefix.startswith(b"\xff\xd8\xff") and tail.endswith(b"\xff\xd9"):
            media, extension = "image/jpeg", "jpg"
        else:
            raise unsupported()
    else:
        raise unsupported()
    supplied = unicodedata.normalize("NFKC", original).replace("\\", "/").rsplit("/", 1)[-1]
    stem = re.sub(r"[^A-Za-z0-9 _-]+", "_", supplied.rsplit(".", 1)[0]).strip(" _-")
    filename = f"{stem[:100] or 'artifact'}.{extension}"
    file.seek(0)
    digest = sha256()
    while block := file.read(1024 * 1024):
        digest.update(block)
    file.seek(0)
    return ArtifactUpload(fields, file, filename, media, size, digest.hexdigest())
