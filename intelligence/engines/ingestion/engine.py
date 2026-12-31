"""E01: type and modality detection from bytes, hash verification, page references."""

import hashlib
import io
import json
from typing import Any
from uuid import UUID

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, limitation
from intelligence.contracts.engine import InputValidationError, Readiness
from intelligence.contracts.services import Services
from vaidya_contracts import parse
from vaidya_contracts.models import Artifact, EngineRequest, ErrorCode

MAX_BYTES = 50 * 1024 * 1024
MAX_PAGES = 200
MAX_PIXELS = 40_000_000
SUPPORTED_MODALITIES = ("DOCUMENT", "CLINICAL_TEXT", "STRUCTURED", "XRAY")
DICOM_MODALITIES = {"CR": "XRAY", "DX": "XRAY", "CT": "CT", "MR": "MRI"}


def load_artifact(services: Services, request: EngineRequest) -> tuple[Artifact, bytes]:
    """The single artifact of a request, checked for ownership and integrity."""
    if services.artifacts is None:
        raise unavailable(ErrorCode.DEPENDENCY_UNAVAILABLE, "No artifact store is configured.")
    if len(request.artifact_ids) != 1:
        raise InputValidationError("exactly one artifact id is required")
    artifact_id: UUID = request.artifact_ids[0]
    try:
        artifact, data = services.artifacts.get(request.workspace_id, artifact_id)
    except KeyError:
        raise EngineFailure(ErrorCode.NOT_FOUND, "The artifact was not found.") from None
    if (artifact.workspace_id, artifact.case_id) != (request.workspace_id, request.case_id):
        raise InputValidationError("the artifact belongs to another workspace or case")
    if len(data) > MAX_BYTES:
        raise EngineFailure(ErrorCode.PAYLOAD_TOO_LARGE, "The artifact exceeds the size limit.")
    if hashlib.sha256(data).hexdigest() != artifact.sha256:
        raise EngineFailure(
            ErrorCode.VALIDATION_FAILED, "The content hash differs from Artifact.sha256."
        )
    return artifact, data


def sniff(data: bytes) -> str:
    """Media type from content only."""
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[128:132] == b"DICM":
        return "application/dicom"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = "\x00"
    if any(ord(c) < 32 and c not in "\t\r\n\f" for c in text):
        raise EngineFailure(
            ErrorCode.UNSUPPORTED_MEDIA_TYPE, "The content type is not on the allow-list."
        )
    return "application/json" if text.lstrip().startswith(("{", "[")) else "text/plain"


def _corrupt() -> EngineFailure:
    return EngineFailure(ErrorCode.VALIDATION_FAILED, "The container is corrupt or encrypted.")


def _too_large() -> EngineFailure:
    return EngineFailure(ErrorCode.PAYLOAD_TOO_LARGE, "Page or pixel limit exceeded.")


def count_pages(media_type: str, data: bytes) -> int | None:
    """Page count of a PDF, 1 for a raster image, None where pages do not apply."""
    if media_type == "application/pdf":
        import pypdfium2 as pdfium  # type: ignore[import-untyped]
        import pypdfium2.raw as raw  # type: ignore[import-untyped]

        try:
            pdf = pdfium.PdfDocument(data)
            pages = len(pdf)
            # An owner-password file opens without a password but is still encrypted.
            encrypted = raw.FPDF_GetSecurityHandlerRevision(pdf) != -1
            pdf.close()
        except pdfium.PdfiumError:
            raise _corrupt() from None
        if encrypted:
            raise _corrupt()
        if pages > MAX_PAGES:
            raise _too_large()
        if pages == 0:
            raise _corrupt()
        return pages
    if media_type in ("image/png", "image/jpeg"):
        from PIL import Image

        try:
            with Image.open(io.BytesIO(data)) as image:
                if image.width * image.height > MAX_PIXELS:
                    raise _too_large()
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                image.load()  # verify() does not read JPEG pixel data, so truncation passes it
        except Image.DecompressionBombError:
            raise _too_large() from None
        except (OSError, SyntaxError, ValueError):
            raise _corrupt() from None
        return 1
    return None


def _modality(artifact: Artifact, media_type: str, data: bytes) -> str:
    if media_type == "application/pdf":
        return "DOCUMENT"
    if media_type == "text/plain":
        return "STRUCTURED" if artifact.kind.value == "STRUCTURED_DATA" else "CLINICAL_TEXT"
    if media_type == "application/json":
        return "STRUCTURED"
    if media_type == "application/dicom":
        import pydicom

        try:
            header = pydicom.dcmread(io.BytesIO(data), stop_before_pixels=True)
        except Exception:  # pydicom raises many types on malformed input
            raise _corrupt() from None
        return DICOM_MODALITIES.get(str(header.get("Modality", "")), "OTHER")
    # A raster image carries no modality: only the declared kind can disambiguate it.
    if artifact.kind.value == "CLINICAL_DOCUMENT":
        return "DOCUMENT"
    return artifact.modality.value if artifact.kind.value == "MEDICAL_IMAGE" else "OTHER"


class IngestionEngine(BaseEngine):
    engine_id = "E01"
    version = "0.1.0"

    def operations(self) -> dict[str, Operation]:
        return {"inspect_artifact": self._inspect, "split_document": self._split}

    def check_readiness(self) -> Readiness:
        if self.services.artifacts is None:
            return Readiness(ready=False, reasons=("no artifact store is configured",))
        return Readiness(ready=True)

    def _accept(self, request: EngineRequest) -> tuple[Artifact, str, str, int | None]:
        artifact, data = load_artifact(self.services, request)
        media_type = sniff(data)
        if media_type == "application/json":
            try:
                json.loads(data)
            except (ValueError, RecursionError):
                raise _corrupt() from None
        if artifact.media_type not in (media_type, "application/octet-stream") and not (
            media_type == "text/plain" and artifact.media_type.startswith("text/")
        ):
            raise EngineFailure(
                ErrorCode.UNSUPPORTED_MEDIA_TYPE,
                "The content does not match the declared media type.",
            )
        pages = count_pages(media_type, data)
        modality = _modality(artifact, media_type, data)
        if modality not in SUPPORTED_MODALITIES:
            raise EngineFailure(
                ErrorCode.UNSUPPORTED_MODALITY,
                f"Unsupported or undeterminable modality. Supported: {', '.join(SUPPORTED_MODALITIES)}.",
            )
        return artifact, media_type, modality, pages

    def _inspect(self, request: EngineRequest) -> Outcome:
        artifact, media_type, modality, pages = self._accept(request)
        accepted = parse(
            Artifact,
            dump(artifact)
            | {
                "media_type": media_type,
                "modality": modality,
                "validation_status": "ACCEPTED",
                "rejection_error": None,
            },
        )
        output: dict[str, Any] = {"artifact": dump(accepted), "page_count": pages}
        return Outcome(
            output=output,
            requires_review=False,
            limitations=[
                limitation(
                    "NO_MALWARE_SCAN",
                    "Malware scanning is a platform step and was not performed here.",
                )
            ],
        )

    def _split(self, request: EngineRequest) -> Outcome:
        artifact, _, _, pages = self._accept(request)
        if pages is None:
            raise InputValidationError("the artifact has no pages to split")
        return Outcome(
            output={
                "pages": [{"artifact_id": str(artifact.id), "page": n} for n in range(1, pages + 1)]
            },
            requires_review=False,
        )
