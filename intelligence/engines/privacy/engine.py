"""E02: cue-and-pattern detection of direct identifiers, redaction and provider eligibility."""

import hashlib
import io
import re
from typing import Any

from intelligence.contracts.base import BaseEngine, EngineFailure, Operation, Outcome, unavailable
from intelligence.contracts.build import dump, limitation, record, stable_id
from intelligence.contracts.engine import InputValidationError
from intelligence.engines.document.reading import MIN_READABLE_SCORE, UNREADABLE, read_pages
from intelligence.engines.ingestion.engine import load_artifact, sniff
from vaidya_contracts.models import Artifact, EngineRequest, ErrorCode, Limitation

DATE = r"(?:[A-Z][a-z]{2,8}\.? \d{1,2}(?:st|nd|rd|th)?,? \d{4}|\d{1,2}(?:st|nd|rd|th) [A-Z][a-z]{2,8},? \d{4}|\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}|\d{1,2}[ \-]?[A-Z][a-z]{2,8}[ \-,]*\d{4})"
_UP, _LETTER = "A-Z\u00c0-\u00d6\u00d8-\u00de", "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
NAME_WORD = rf"[{_UP}](?:(?:[{_LETTER}]|['\u2019\-](?=[{_LETTER}]))+|\.)(?![{_LETTER}])"
NAME = rf"{NAME_WORD}(?:[ \t]?{NAME_WORD}){{0,3}}"
# A person written without a label: two or three capitalised words, none of them a common
# clinical or organisational word ("discussed with Cardiac Surgery" is not a person).
NOT_PERSON = r"(?:The|A|An|His|Her|Their|Patient|Family|Team|Staff|Nurse|Doctor|Department|Dept|Unit|Clinic|Hospital|Ward|Service|Services|Surgery|Medicine|Medical|Disease|Diseases|Care|Cardiac|Cardiology|Radiology|Oncology|Neurology|Nephrology|Pathology|Pharmacy|Emergency|Infectious|Intensive|Social|Physical|Internal|General|Blood|Breast|Chest|Bank|Cancer|On|Of|And)"
PERSON_WORD = (
    rf"(?!{NOT_PERSON}\b)[{_UP}](?=['\u2019]?[{_LETTER}]*[a-z\u00df-\u00f6])"
    rf"(?:[{_LETTER}]|['\u2019\-](?=[{_LETTER}]))+"
)
PERSON = rf"({PERSON_WORD}(?:[ \t]+{PERSON_WORD}){{1,2}})(?![{_LETTER}])"
CONTACT = r"(?i:\b(?:spoke|spoken|talked|discussed|reviewed|met|confirmed|counsell?ed)\b[^.\n]{0,40}?\bwith|\b(?:informed|updated|phoned|telephoned|called|accompanied\s+by))"
KIN = r"(?i:\b(?:husband|wife|spouse|partner|son|daughter|mother|father|brother|sister|friend|neighbou?r|care(?:giver|r))\b),?"
# (type, pattern); group 1, when present, is the identifier itself.
PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = tuple(
    (kind, re.compile(pattern))
    for kind, pattern in (
        ("EMAIL", r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+"),
        ("URL", r"https?://\S+"),
        ("IP_ADDRESS", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
        ("SSN", r"\b\d{3}-\d{2}-\d{4}\b"),
        ("NATIONAL_ID", r"\b\d{4} \d{4} \d{4}\b"),
        (
            "NATIONAL_ID",
            r"(?i:\b(?:aadhaar|aadhar)(?:\s*(?:no\.?|number))?)\s*[:#\-]?\s*(\d{4}[ \-]?\d{4}[ \-]?\d{4})",
        ),
        (
            "MRN",
            r"(?i:\b(?:MRN|UHID|medical\s*record\s*(?:no\.?|number)|patient\s*id|hospital(?=\s*(?:no\b|number|[:#\-])))(?:\s*(?:no\.?|number))?)\s*[:#.\-]?\s*((?=[A-Za-z\-/]*\d)[A-Za-z0-9\-/]+)",
        ),
        (
            "DATE_OF_BIRTH",
            rf"(?i:\b(?:D[O0]\.?[B8]\.?|date\s*of\s*birth|born(?:\s*on)?))\s*[:.\-]?\s*({DATE})",
        ),
        (
            "PHONE",
            r"(?<![\w.])(?:\+\d{1,3}[ \-]?)?(?:\(\d{3}\)[ \-]?|\d{3}[\-.])\d{3}[\-.]\d{4}(?![\w.])",
        ),
        ("PHONE", r"(?<![\w.])(?:\+91[ \-]?)?[6-9]\d{4}[ \-]?\d{5}(?![\w.])"),
        (
            "PHONE",
            r"(?i:\b(?:phone|tel|mobile|contact)(?:\s*(?:no\.?|number))?)\s*[:#.]?\s*(\+?\d[\d ()\-.]{5,}\d)",
        ),
        (
            "ADDRESS",
            r"(?i:\baddress)\s*[:\-]\s*([^\n]+(?:\n(?![^\n:]{2,30}:)[^\n]*(?:,|\b\d{5,6}\b)[^\n]*)*)",
        ),
        (
            "NAME",
            r"(?i:\b(?:patient\s*name|name|pt))\s*[:\-][ \t]*((?=[A-Za-z])(?:(?![ \t]{2})[^\n,;|:]){2,60})",
        ),
        (
            "NAME",
            rf"(?i:\b(?:patient\s*name|name|patient|guardian|next\s*of\s*kin))\s*:\s*({NAME})",
        ),
        (
            "NAME",
            rf"\b(?:Mr|Mrs|Ms|Miss|Dr|Prof)\.?[ \t]+({NAME_WORD}(?:[ \t]{{1,3}}{NAME_WORD}){{0,3}})",
        ),
        # The colon is often lost or read as a full stop in scans.
        ("NAME", rf"(?i:\bpatient[ \t]*name)[ \t]*\.?[ \t]*{PERSON}"),
        ("NAME_CUE", rf"{CONTACT}[ \t]+{PERSON}"),
        ("NAME_CUE", rf"{KIN}[ \t]+{PERSON}"),
    )
)
DICOM_TAGS = (
    "PatientName",
    "PatientID",
    "PatientBirthDate",
    "PatientAddress",
    "PatientTelephoneNumbers",
    "OtherPatientIDs",
    "AccessionNumber",
    "ReferringPhysicianName",
    "PerformingPhysicianName",
    "InstitutionName",
    "InstitutionAddress",
    "OperatorsName",
)


CUE = re.compile(
    r"(?i)\b(?:patient\s*name|name|d[o0][b8]|date\s*of\s*birth|uhid|mrn|aadhaar|aadhar)\b(?:\s*(?:no\.?|number))?\s*[:#\-]"
)


def unparsed_cues(text: str) -> int:
    """Identifier labels with no detected value on their line. Any one fails eligibility closed."""
    spans = find_identifiers(text)
    missed = 0
    for cue in CUE.finditer(text):
        end = text.find("\n", cue.end())
        end = len(text) if end < 0 else end
        if text[cue.end() : end].strip() and not any(
            cue.start() < e and s < end for s, e, _ in spans
        ):
            missed += 1
    return missed


def find_identifiers(text: str) -> list[tuple[int, int, str]]:
    """Non-overlapping (start, end, type) spans. A found name is also matched elsewhere in the text."""
    spans: list[tuple[int, int, str]] = []
    for kind, pattern in PATTERNS:
        for match in pattern.finditer(text):
            group = 1 if pattern.groups else 0
            spans.append((match.start(group), match.end(group), kind))
    words = {
        w
        for s, e, k in spans
        if k == "NAME"
        for w in re.findall(rf"[{_LETTER}'\u2019\-]{{3,}}", text[s:e])
    }
    # A name found only by a nearby phrase is repeated in full, never word by word.
    words |= {text[s:e] for s, e, k in spans if k == "NAME_CUE"}
    for word in words:
        spans += [
            (m.start(), m.end(), "NAME") for m in re.finditer(rf"\b{re.escape(word)}\b", text)
        ]
    spans = [(s, e, "NAME" if k == "NAME_CUE" else k) for s, e, k in spans]
    merged: list[tuple[int, int, str]] = []
    for start, end, kind in sorted(spans, key=lambda s: (s[0], -s[1])):
        if merged and start < merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]), merged[-1][2])
        else:
            merged.append((start, end, kind))
    return merged


def redact_text(text: str) -> str:
    for start, end, kind in reversed(find_identifiers(text)):
        text = f"{text[:start]}[{kind}]{text[end:]}"
    return text


class PrivacyEngine(BaseEngine):
    engine_id = "E02"
    version = "0.1.0-rules"

    def operations(self) -> dict[str, Operation]:
        return {"scan_identifiers": self._scan, "redact": self._redact, "classify": self._classify}

    def _limitations(self) -> list[Limitation]:
        return [
            limitation(
                "RULE_BASED_DETECTION",
                "Cue and pattern rules only, no NER model. Names without a label or title, unusual formats and other-language text are missed.",
            ),
            limitation("NOT_DEIDENTIFICATION", "No claim of complete de-identification."),
            limitation(
                "BURNED_IN_NOT_CHECKED", "Burned-in annotations in image pixels are not checked."
            ),
        ]

    def _input(
        self, request: EngineRequest
    ) -> tuple[Artifact | None, list[tuple[int | None, str]], list[dict[str, Any]], bool]:
        """(artifact, [(page, text)], DICOM identifiers, fully_read)."""
        if "text" in request.payload:
            text = request.payload["text"]
            if not isinstance(text, str) or request.artifact_ids:
                raise InputValidationError("give either payload.text (a string) or one artifact")
            return None, [(None, text)], [], True
        artifact, data = load_artifact(self.services, request)
        if sniff(data) == "application/dicom":
            return artifact, [], _dicom_identifiers(data), False  # pixels are never inspected
        reading = read_pages(data, self.services.cancelled)
        if reading.ocr_missing:
            raise unavailable(
                ErrorCode.ENGINE_UNAVAILABLE,
                "OCR is unavailable, so the artifact cannot be scanned.",
            )
        texts: list[tuple[int | None, str]] = [(p["page"], p["text"]) for p in reading.pages]
        # A weakly read cue ("MRN:") would hide its identifier, so low OCR scores also count as unscanned.
        complete = all(
            p["source"] != "unreadable"
            and UNREADABLE not in p["text"]
            and all((b["ocr_confidence"] or 1.0) >= MIN_READABLE_SCORE for b in p["blocks"])
            for p in reading.pages
        )
        return artifact, texts, [], complete

    def _identifiers(self, texts: list[tuple[int | None, str]]) -> list[dict[str, Any]]:
        # Never the matched text: only type and position.
        return [
            {"type": k, "start": s, "end": e, "page": page}
            for page, t in texts
            for s, e, k in find_identifiers(t)
        ]

    def _scan(self, request: EngineRequest) -> Outcome:
        _, texts, dicom, complete = self._input(request)
        found = dicom + self._identifiers(texts)
        outcome = Outcome(
            output={"identifiers": found, "count": len(found)}, limitations=self._limitations()
        )
        if not complete:
            outcome.partial = True
            outcome.errors.append(
                (ErrorCode.OCR_UNREADABLE, "Some content could not be read reliably.")
            )
        return outcome

    def _redact(self, request: EngineRequest) -> Outcome:
        if "text" not in request.payload:
            source, data = load_artifact(self.services, request)
            if sniff(data) == "application/dicom":
                return self._redact_dicom(request, source, data)
        artifact, texts, _, complete = self._input(request)
        if not complete:
            raise EngineFailure(
                ErrorCode.SAFETY_BLOCKED,
                "Unreadable or weakly read content cannot be redacted reliably.",
            )
        if any(unparsed_cues(t) for _, t in texts):
            raise EngineFailure(
                ErrorCode.SAFETY_BLOCKED,
                "An identifier label has a value that was not recognised; nothing was redacted.",
            )
        redacted = "\f".join(redact_text(t) for _, t in texts)
        if find_identifiers(redacted):
            raise EngineFailure(ErrorCode.SAFETY_BLOCKED, "Identifiers remain after redaction.")
        outcome = Outcome(output={"redacted_text": redacted}, limitations=self._limitations())
        if artifact is not None:
            assert self.services.artifacts is not None and outcome.output is not None  # noqa: S101
            outcome.output["artifact"] = dump(
                self._store(request, artifact, redacted.encode("utf-8"))
            )
            outcome.limitations.append(
                limitation(
                    "TEXT_ONLY_DERIVATIVE",
                    "The derivative is redacted plain text; layout and images are not carried over.",
                )
            )
        return outcome

    def _redact_dicom(self, request: EngineRequest, source: Artifact, data: bytes) -> Outcome:
        content = _blank_dicom_metadata(data)
        derived = self._store(request, source, content, media_type="application/dicom")
        return Outcome(
            output={"artifact": dump(derived)},
            limitations=[
                *self._limitations(),
                limitation(
                    "DICOM_METADATA_ONLY",
                    "Text and date fields, private tags, overlays and embedded documents were "
                    "cleared. Pixels and UIDs are unchanged; this is not de-identification.",
                ),
            ],
        )

    def _store(
        self,
        request: EngineRequest,
        source: Artifact,
        content: bytes,
        media_type: str = "text/plain",
    ) -> Artifact:
        image = media_type == "application/dicom"
        if not content:
            raise InputValidationError("there is no text to redact")
        new_id = stable_id("E02", source.id, hashlib.sha256(content).hexdigest())
        derived = record(
            Artifact,
            request,
            self.engine_id,
            self.version,
            id=new_id,
            parents=[source.id],
            kind=source.kind.value if image else "CLINICAL_DOCUMENT",
            modality=source.modality.value if image else "CLINICAL_TEXT",
            filename="redacted.dcm" if image else "redacted.txt",
            media_type=media_type,
            size_bytes=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
            storage_key=f"derived/{request.workspace_id}/{new_id}",
            data_classification="UNCLASSIFIED",
            validation_status="PENDING",
            rejection_error=None,
        )
        assert self.services.artifacts is not None  # noqa: S101 - load_artifact already required it
        self.services.artifacts.put_derived(derived, content)
        return derived

    def _classify(self, request: EngineRequest) -> Outcome:
        artifact, texts, dicom, complete = self._input(request)
        found = dicom + self._identifiers(texts)
        declared = artifact.data_classification.value if artifact else "UNCLASSIFIED"
        reasons = []
        if declared == "UNCLASSIFIED":
            reasons.append(
                "No SYNTHETIC or DEIDENTIFIED declaration exists; a clean scan cannot grant one."
            )
        if found:
            reasons.append(f"{len(found)} possible direct identifiers detected.")
        if not complete:
            reasons.append("Some content could not be read reliably.")
        if missed := sum(unparsed_cues(t) for _, t in texts):
            reasons.append(f"{missed} identifier label(s) have a value that was not recognised.")
        if artifact and artifact.media_type.startswith(("image/", "application/dicom")):
            reasons.append("Image pixels are not checked for burned-in identifiers.")
        eligible = not reasons
        return Outcome(
            output={
                "data_classification": declared if eligible else "UNCLASSIFIED",
                "external_provider_eligible": eligible,
                "reasons": reasons,
            },
            limitations=self._limitations(),
        )


# Value types that can hold names, numbers, dates or free text.
_TEXT_VRS = {"PN", "LO", "SH", "LT", "UT", "ST", "DA", "DT", "TM", "AS", "AE", "UC", "UR"}


# Binary values that can hide anything are dropped unless needed to decode the image.
_BINARY_VRS = {"UN", "OB", "OW", "OF", "OD", "OL", "OV", "OB or OW", "US or SS or OW"}
_DECODING = {
    "PixelData",
    "FileMetaInformationVersion",
    "RedPaletteColorLookupTableData",
    "GreenPaletteColorLookupTableData",
    "BluePaletteColorLookupTableData",
}
_FILE_META = {
    "FileMetaInformationGroupLength",
    "FileMetaInformationVersion",
    "MediaStorageSOPClassUID",
    "MediaStorageSOPInstanceUID",
    "TransferSyntaxUID",
    "ImplementationClassUID",
}


def _blank_dicom_metadata(data: bytes) -> bytes:
    import io

    import pydicom

    try:
        image = pydicom.dcmread(io.BytesIO(data))
        image.remove_private_tags()

        def blank(dataset: Any) -> None:
            for element in list(dataset):
                if (
                    0x6000 <= element.tag.group <= 0x60FF
                    or element.tag.group == 0xFFFC
                    or element.keyword == "EncapsulatedDocument"
                    or (element.VR in _BINARY_VRS and element.keyword not in _DECODING)
                ):
                    del dataset[element.tag]
                elif element.VR == "SQ":
                    for item in element.value:
                        blank(item)
                elif element.VR in _TEXT_VRS or element.keyword in DICOM_TAGS:
                    element.value = ""

        blank(image)
        if getattr(image, "file_meta", None) is not None:
            for element in list(image.file_meta):
                if element.keyword not in _FILE_META:
                    del image.file_meta[element.tag]
        image.preamble = b"\0" * 128
        out = io.BytesIO()
        image.save_as(out)
    except Exception as exc:  # malformed input is rejected, never passed through
        raise InputValidationError("the DICOM file could not be rewritten") from exc
    return out.getvalue()


def _dicom_identifiers(data: bytes) -> list[dict[str, Any]]:
    import pydicom

    try:
        header = pydicom.dcmread(io.BytesIO(data), stop_before_pixels=True)
    except Exception:  # pydicom raises many types on malformed input
        raise EngineFailure(ErrorCode.VALIDATION_FAILED, "The DICOM file is corrupt.") from None
    return [
        {
            "type": "DICOM_TAG",
            "tag": tag,
            "start": 0,
            "end": len(str(header.get(tag))),
            "page": None,
        }
        for tag in DICOM_TAGS
        if str(header.get(tag) or "")
    ]
