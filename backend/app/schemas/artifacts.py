from dataclasses import dataclass
from typing import BinaryIO

from pydantic import BaseModel, ConfigDict

from vaidya_contracts.models import Artifact, ArtifactDataClassification, ArtifactKind, Modality

MAX_ARTIFACT_BYTES = 200 * 1024 * 1024
MAX_DOCUMENT_BYTES = 50 * 1024 * 1024
MAX_UPLOAD_BYTES = MAX_ARTIFACT_BYTES + 64 * 1024


class UploadFields(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: ArtifactKind
    modality: Modality
    data_classification: ArtifactDataClassification


@dataclass(frozen=True)
class ArtifactUpload:
    fields: UploadFields
    file: BinaryIO
    filename: str
    media_type: str
    size: int
    sha256: str


class ArtifactPage(BaseModel):
    items: list[Artifact]
    next_cursor: str | None
