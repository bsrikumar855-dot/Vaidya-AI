"""DICOM metadata redaction clears identifying fields and never claims de-identification."""

import io

import pydicom
from pydicom.dataset import Dataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from intelligence.engines.privacy.engine import _blank_dicom_metadata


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

    cleaned = _blank_dicom_metadata(raw.getvalue())

    assert b"Zorvane" not in cleaned.replace(b"ZORVANE", b"Zorvane")
    assert b"Quill" not in cleaned and b"SYN-991" not in cleaned and b"19700101" not in cleaned
    assert pydicom.dcmread(io.BytesIO(cleaned)).PixelData == b"\x01\x02\x03\x04"
