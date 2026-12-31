"""DICOM metadata redaction clears identifying fields and never claims de-identification."""

import io
from uuid import UUID

import pydicom
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from intelligence.contracts.engine import run_engine
from intelligence.contracts.services import Services
from intelligence.engines.privacy.engine import redact_text
from intelligence.providers.storage.memory import MemoryArtifactStore
from intelligence.tests.test_document_engines import add, request


def test_identifying_metadata_is_cleared_and_pixels_kept() -> None:
    image = Dataset()
    image.file_meta = FileMetaDataset()
    image.file_meta.TransferSyntaxUID = ExplicitVRLittleEndian
    image.file_meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.7"
    image.file_meta.MediaStorageSOPInstanceUID = generate_uid()
    image.file_meta.SourceApplicationEntityTitle = "ZORVANE_PC"
    image.PatientName = "Zorvane^Quill"
    image.PatientID = "SYN-991"
    image.PatientBirthDate = "19700101"
    image.StudyDescription = "Quill follow-up"
    item = Dataset()
    item.PatientName = "Zorvane^Quill"
    image.ReferencedPatientSequence = [item]
    image.add_new(0x00110010, "LO", "Quill private")
    image.Rows, image.Columns, image.BitsAllocated = 2, 2, 8
    image.add_new(0x7FE00010, "OB", b"\x01\x02\x03\x04")
    raw = io.BytesIO()
    image.save_as(raw, enforce_file_format=True)

    image.add_new(0x00109999, "UN", b"Quill hidden")
    image.add_new(0x60003000, "OW", b"Quill overlay!")
    image.add_new(0x00420011, "OB", b"Quill document")
    image.file_meta.PrivateInformationCreatorUID = "1.2.3"
    image.file_meta.PrivateInformation = b"Quill meta"
    raw = io.BytesIO()
    image.save_as(raw, enforce_file_format=True)

    store = MemoryArtifactStore()
    artifact_id = add(
        store,
        raw.getvalue(),
        kind="MEDICAL_IMAGE",
        modality="XRAY",
        media_type="application/dicom",
        data_classification="SYNTHETIC",
    )
    result = run_engine(
        request("E02", "redact", artifact_ids=[artifact_id]), Services(artifacts=store)
    )
    assert result.output is not None, result.errors
    assert "DICOM_METADATA_ONLY" in [n.code for n in result.limitations]
    made = result.output["artifact"]
    derived, cleaned = store.get(UUID(made["workspace_id"]), UUID(made["id"]))
    assert derived.data_classification.value == "UNCLASSIFIED"
    assert UUID(artifact_id) in derived.provenance.parent_ids

    assert b"Zorvane" not in cleaned.replace(b"ZORVANE", b"Zorvane")
    assert b"Quill" not in cleaned and b"SYN-991" not in cleaned and b"19700101" not in cleaned
    assert pydicom.dcmread(io.BytesIO(cleaned)).PixelData == b"\x01\x02\x03\x04"


def test_names_with_inner_capitals_apostrophes_and_accents_are_redacted_whole() -> None:
    for text in (
        "Dr. McDonald",
        "Mr. DeSouza",
        "Mrs. O'Brien",
        "Husband Rahul O'Connor present",
        "Mr. Jos\u00e9 \u00c1lvarez",
    ):
        cleaned = redact_text(text)
        for leftover in ("Donald", "Souza", "Brien", "Connor", "\u00c1lvarez", "Jos"):
            assert leftover not in cleaned, (text, cleaned)
