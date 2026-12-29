"""E06, E11, E16, E17, E21 and the model-service client. Synthetic data only, no network."""

import hashlib
from io import BytesIO
from typing import Any
from uuid import UUID, uuid4

import httpx
import numpy as np
import pytest
from PIL import Image
from pydicom.dataset import FileDataset, FileMetaDataset
from pydicom.uid import ExplicitVRLittleEndian, generate_uid

from intelligence.contracts import run_engine
from intelligence.contracts.services import Services
from intelligence.providers.storage.memory import MemoryArtifactStore
from intelligence.providers.storage.model_client import ModelServiceClient, ModelServiceError
from vaidya_contracts import parse, validate
from vaidya_contracts.models import Artifact, EngineRequest, ErrorCode

WORKSPACE, CASE = str(uuid4()), str(uuid4())
NOW = "2026-01-01T00:00:00Z"
MODEL_ID = "torchxrayvision-densenet121-res224-all"
SHA = "a" * 64


def envelope(**over: Any) -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "id": str(uuid4()),
        "workspace_id": WORKSPACE,
        "case_id": CASE,
        "correlation_id": str(uuid4()),
        "execution_id": str(uuid4()),
        "created_at": NOW,
        "provenance": {
            "produced_by": "test",
            "producer_version": "1",
            "source_artifact_ids": [],
            "parent_ids": [],
            "notes": None,
        },
    } | over


def run(engine: str, operation: str, services: Services | None = None, *, artifacts=(), **payload):
    request = parse(
        EngineRequest,
        envelope(
            engine_id=engine,
            operation=operation,
            artifact_ids=[str(a) for a in artifacts],
            payload=payload,
            timeout_ms=1000,
            max_cost_usd=0,
            allow_external_providers=False,
        ),
    )
    return run_engine(request, services).model_dump(mode="json")


def codes(result: dict[str, Any]) -> set[str]:
    return {e["code"] for e in result["errors"]}


def png(array: np.ndarray, **save: Any) -> bytes:
    buffer = BytesIO()
    Image.fromarray(array).save(buffer, format="PNG", **save)
    return buffer.getvalue()


def gradient(height: int = 256, width: int = 256) -> np.ndarray:
    return np.tile(np.arange(width, dtype=np.uint8), (height, 1))


def dicom(**tags: Any) -> bytes:
    meta = FileMetaDataset()
    meta.MediaStorageSOPClassUID = "1.2.840.10008.5.1.4.1.1.1.1"
    meta.MediaStorageSOPInstanceUID = generate_uid()
    meta.TransferSyntaxUID = ExplicitVRLittleEndian
    ds = FileDataset(None, {}, file_meta=meta, preamble=b"\0" * 128)
    values = {
        "Modality": "DX",
        "BodyPartExamined": "CHEST",
        "ViewPosition": "PA",
        "PhotometricInterpretation": "MONOCHROME2",
        "PatientName": "SYNTHETIC^NOBODY",
        "Rows": 256,
        "Columns": 256,
        "BitsAllocated": 16,
        "BitsStored": 12,
        "HighBit": 11,
        "PixelRepresentation": 0,
        "SamplesPerPixel": 1,
        "BurnedInAnnotation": "NO",
        "PixelSpacing": [0.14, 0.14],
    } | tags
    for name, value in values.items():
        setattr(ds, name, value)
    ds.PixelData = (np.tile(np.arange(256, dtype=np.uint16), (256, 1)) * 16).tobytes()
    buffer = BytesIO()
    ds.save_as(buffer, enforce_file_format=True)
    return buffer.getvalue()


def stored(content: bytes, modality: str = "XRAY", **over: Any) -> tuple[MemoryArtifactStore, UUID]:
    artifact = parse(
        Artifact,
        envelope(
            kind="MEDICAL_IMAGE",
            modality=modality,
            filename="synthetic.bin",
            media_type="application/octet-stream",
            size_bytes=len(content),
            sha256=hashlib.sha256(content).hexdigest(),
            storage_key="k",
            data_classification="SYNTHETIC",
            validation_status="ACCEPTED",
            rejection_error=None,
        )
        | over,
    )
    store = MemoryArtifactStore()
    store.add(artifact, content)
    return store, artifact.id


def check(content: bytes, **kw: Any) -> dict[str, Any]:
    store, artifact = stored(content, **kw)
    return run("E06", "check_suitability", Services(artifacts=store), artifacts=[artifact])


def reasons(result: dict[str, Any]) -> set[str]:
    return {r["code"] for r in result["output"]["reasons"]}


# --- E06 suitability -------------------------------------------------------------------------


def test_frontal_chest_dicom_is_suitable() -> None:
    result = check(dicom())
    assert result["output"]["suitable"] is True
    assert "CHEST_NOT_VERIFIED" in {x["code"] for x in result["limitations"]}


@pytest.mark.parametrize(
    ("tags", "reason"),
    [
        ({"Modality": "CT"}, "UNSUPPORTED_MODALITY_TAG"),
        ({"ViewPosition": "LL"}, "NOT_FRONTAL"),
        ({"BodyPartExamined": "HAND"}, "NOT_CHEST"),
        ({"BurnedInAnnotation": "YES"}, "BURNED_IN_ANNOTATION"),
        ({"PixelRepresentation": 1}, "SIGNED_PIXELS"),
    ],
)
def test_unsuitable_dicom(tags: dict[str, Any], reason: str) -> None:
    assert reason in reasons(check(dicom(**tags)))


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        (b"not an image", "UNSUPPORTED_FORMAT"),
        (b"\x89PNG\r\n\x1a\nbroken", "CORRUPT_IMAGE"),
        (png(gradient(100, 100)), "LOW_RESOLUTION"),
        (png(gradient(225, 600)), "CROPPED"),
        (png(np.zeros((256, 256), dtype=np.uint8)), "EMPTY_IMAGE"),
        (png(np.dstack([gradient(), gradient() // 2, gradient() // 4])), "NOT_GRAYSCALE"),
    ],
)
def test_unsuitable_content(content: bytes, reason: str) -> None:
    result = check(content)
    assert result["output"]["suitable"] is False
    assert reason in reasons(result)


def test_png_carries_unverified_limitations() -> None:
    result = check(png(gradient()))
    assert result["output"]["suitable"] is True
    assert {"MODALITY_UNVERIFIED", "VIEW_UNVERIFIED"} <= {x["code"] for x in result["limitations"]}


def test_undeclared_modality_other_case_and_missing_store() -> None:
    assert check(png(gradient()), modality="CT")["output"]["suitable"] is False
    assert codes(check(png(gradient()), case_id=str(uuid4()))) == {"NOT_FOUND"}
    assert codes(run("E06", "check_suitability", artifacts=[uuid4()])) == {"ENGINE_UNAVAILABLE"}


# --- E06 classification and client -----------------------------------------------------------


def service_client(handler: Any) -> ModelServiceClient:
    transport = httpx.MockTransport(handler)
    return ModelServiceClient(client=httpx.Client(transport=transport, base_url="http://model"))


def answer(scores: list[dict[str, Any]], seen: list[bytes] | None = None) -> Any:
    def handler(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request.content)
        return httpx.Response(
            200,
            json={
                "model": {
                    "model_id": MODEL_ID,
                    "version": "test",
                    "checksum_sha256": SHA,
                    "provider": "test",
                },
                "input_sha256": hashlib.sha256(request.content).hexdigest(),
                "scores": scores,
                "duration_ms": 3,
            },
        )

    return handler


def classify(content: bytes, client: ModelServiceClient | None) -> dict[str, Any]:
    store, artifact = stored(content)
    services = Services(artifacts=store, model_client=client)
    return run("E06", "classify_image", services, artifacts=[artifact])


def test_without_a_model_classification_is_model_unavailable() -> None:
    result = classify(dicom(), None)
    assert result["status"] == "UNAVAILABLE"
    assert codes(result) == {"MODEL_UNAVAILABLE"}
    assert not result["findings"] and result["output"] is None


def test_unsuitable_input_never_reaches_the_model() -> None:
    def fail(request: httpx.Request) -> httpx.Response:
        raise AssertionError("must not be called")

    assert codes(classify(dicom(ViewPosition="LL"), service_client(fail))) == {
        "UNSUPPORTED_MODALITY"
    }
    assert codes(classify(png(gradient(100, 100)), service_client(fail))) == {"VALIDATION_FAILED"}


def test_scores_become_reviewable_uncalibrated_observations() -> None:
    seen: list[bytes] = []
    scores = [{"label": "Effusion", "score": 0.25}, {"label": "Mass", "score": 0.5}]
    result = classify(dicom(), service_client(answer(scores, seen)))
    assert result["status"] == "SUCCEEDED" and result["requires_review"]
    assert [f["label"] for f in result["findings"]] == ["Effusion", "Mass"]
    for finding in result["findings"]:
        assert finding["assertion"] == "UNKNOWN" and finding["confidence"] is None
        assert finding["source_spans"] and finding["model_run_id"]
    model_run = result["output"]["model_run"]
    validate("ModelRun", model_run)
    assert model_run["engine_run_id"] == result["run_id"]
    # Only pixels leave the worker: a PNG without DICOM tags or text chunks.
    assert seen[0].startswith(b"\x89PNG") and b"SYNTHETIC" not in seen[0]
    assert Image.open(BytesIO(seen[0])).info == {}


def test_png_metadata_is_stripped_before_sending() -> None:
    from PIL.PngImagePlugin import PngInfo

    info = PngInfo()
    info.add_text("comment", "SECRET-MARKER")
    seen: list[bytes] = []
    classify(
        png(gradient(), pnginfo=info), service_client(answer([{"label": "A", "score": 0}], seen))
    )
    assert seen and b"SECRET-MARKER" not in seen[0]


@pytest.mark.parametrize(
    "scores", [[], [{"label": "A", "score": 1.5}], [{"label": "A", "score": 0.1}] * 2]
)
def test_malformed_model_output_is_discarded(scores: list[dict[str, Any]]) -> None:
    result = classify(dicom(), service_client(answer(scores)))
    assert result["status"] == "FAILED" and codes(result) == {"MODEL_OUTPUT_INVALID"}
    assert not result["findings"]


def test_refusals_and_outages_are_reported_as_they_are() -> None:
    def refuse(request: httpx.Request) -> httpx.Response:
        return httpx.Response(503, json={"error": {"code": "MODEL_UNAVAILABLE", "message": "no"}})

    def down(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    def crash(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, text="boom")

    assert codes(classify(dicom(), service_client(refuse))) == {"MODEL_UNAVAILABLE"}
    assert codes(classify(dicom(), service_client(down))) == {"DEPENDENCY_UNAVAILABLE"}
    with pytest.raises(ModelServiceError) as caught:
        service_client(crash).infer(MODEL_ID, b"x", "image/png", "XRAY", uuid4())
    assert caught.value.code is ErrorCode.DEPENDENCY_UNAVAILABLE


def test_segmentation_is_not_implemented() -> None:
    store, artifact = stored(dicom())
    result = run("E06", "segment_image", Services(artifacts=store), artifacts=[artifact])
    assert codes(result) == {"NOT_IMPLEMENTED"}


# --- observations, graph, fusion, time, traces -----------------------------------------------


def observation(
    label: str,
    *,
    category: str = "LABORATORY",
    value: float | None = None,
    ucum: str | None = "mg/dL",
    at: str | None = NOW,
    assertion: str = "PRESENT",
    **over: Any,
) -> dict[str, Any]:
    quantity = None
    if value is not None:
        quantity = {
            "value": value,
            "unit": ucum or "u",
            "ucum_unit": ucum,
            "reference_low": None,
            "reference_high": None,
        }
    span = {
        "artifact_id": str(uuid4()),
        "page": 1,
        "char_start": None,
        "char_end": None,
        "bounding_box": None,
        "quoted_text": None,
    }
    return (
        envelope(
            category=category,
            label=label,
            code_system=None,
            code=None,
            quantity=quantity,
            text_value=None,
            assertion=assertion,
            observed_at=at,
            source_spans=[span],
            model_run_id=None,
            confidence=None,
            readability="READABLE",
            execution_mode="LIVE",
            limitations=[],
            requires_review=True,
        )
        | over
    )


def literature(observations: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    base = {k: v for k, v in envelope().items() if k not in ("workspace_id", "case_id")}
    text = "Synthetic passage about a synthetic marker."
    source = base | {
        "id": str(uuid4()),
        "source_system": "PUBMED",
        "external_id": "0",
        "title": "Synthetic source",
        "url": "https://example.invalid/0",
        "published_at": None,
        "source_version": None,
        "license": None,
        "retracted": None,
        "retrieved_at": NOW,
        "content_sha256": SHA,
    }
    chunk = base | {
        "id": str(uuid4()),
        "evidence_source_id": source["id"],
        "text": text,
        "text_sha256": SHA,
        "section": None,
        "char_start": 0,
        "char_end": len(text),
        "quality_tier": "UNGRADED",
        "retrieval": None,
    }
    citation = envelope(
        evidence_source_id=source["id"],
        evidence_chunk_id=chunk["id"],
        quoted_text="synthetic marker",
        integrity_status="UNCHECKED",
        stance="UNASSESSED",
    )
    claim = envelope(
        text="A synthetic claim.",
        origin="USER_SUBMITTED",
        parent_claim_id=None,
        citations=[citation],
        observation_ids=[observations[0]["id"]],
        verification_status="UNVERIFIED",
        verification_result_id=None,
        execution_mode="LIVE",
        limitations=[],
        requires_review=True,
    )
    return {"sources": [source], "evidence": [chunk], "claims": [claim]}


def contradiction(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
    return envelope(
        contradiction_type="CLINICAL",
        member_ids=[a["id"], b["id"]],
        member_kind="OBSERVATION",
        description="Synthetic disagreement.",
        severity="LOW",
        resolution="UNRESOLVED",
        resolved_by_review_id=None,
        execution_mode="LIVE",
        limitations=[],
        requires_review=True,
    )


def test_graph_is_deterministic_and_traces_include_contradictions() -> None:
    a, b = observation("marker"), observation("marker", assertion="ABSENT")
    payload = literature([a]) | {"observations": [a, b], "contradictions": [contradiction(a, b)]}
    graph = run("E11", "build_graph", **payload)["output"]
    assert graph == run("E11", "build_graph", **payload)["output"]
    claim = payload["claims"][0]["id"]
    trace = run("E11", "trace_lineage", graph=graph, node_id=claim)["output"]
    # From the claim: its source, its artifact and the contradiction with the other observation.
    assert {
        payload["sources"][0]["id"],
        a["source_spans"][0]["artifact_id"],
        payload["contradictions"][0]["id"],
        b["id"],
    } <= set(trace["path_nodes"])


def test_graph_refuses_dangling_foreign_and_unknown() -> None:
    a = observation("marker")
    payload = literature([a]) | {"observations": [a]}
    assert codes(run("E11", "build_graph", **(payload | {"evidence": []}))) == {"NOT_FOUND"}
    assert codes(run("E11", "build_graph", **(payload | {"sources": []}))) == {"NOT_FOUND"}
    foreign = observation("x", case_id=str(uuid4()))
    assert codes(run("E11", "build_graph", observations=[foreign])) == {"VALIDATION_FAILED"}
    empty = {"nodes": [], "edges": []}
    assert codes(run("E11", "trace_lineage", graph=empty, node_id="x")) == {"NOT_FOUND"}
    assert codes(run("E11", "trace_lineage", graph=1, node_id="x")) == {"VALIDATION_FAILED"}


def test_missing_artifact_fails_the_build() -> None:
    services = Services(artifacts=MemoryArtifactStore())
    result = run("E11", "build_graph", services, observations=[observation("x")])
    assert codes(result) == {"NOT_FOUND"}


def test_fusion_links_across_modalities_and_keeps_disagreement() -> None:
    text = observation("Pleural effusion", category="CONDITION", assertion="ABSENT")
    image = observation("Pleural_effusion", category="IMAGING")
    result = run("E16", "summarize_links", observations=[text, image])
    (link,) = result["output"]["disagreements"]
    assert set(link["observation_ids"]) == {text["id"], image["id"]}
    assert link["modalities"] == ["DOCUMENT", "IMAGE"]
    assert "SINGLE_MODALITY" not in {x["code"] for x in result["limitations"]}
    # Removing one modality is visible.
    alone = run("E16", "summarize_links", observations=[text])
    assert alone["output"]["missing"][0]["absent_modalities"] == ["IMAGE"]
    assert "SINGLE_MODALITY" in {x["code"] for x in alone["limitations"]}


def test_fusion_does_not_judge_across_the_time_window_or_guess_synonyms() -> None:
    old = observation("marker", at="2025-01-01T00:00:00Z", assertion="ABSENT")
    (link,) = run("E16", "link_observations", observations=[old, observation("marker")])["output"][
        "links"
    ]
    assert link["status"] == "UNDETERMINED" and link["reason"] == "OUTSIDE_TIME_WINDOW"
    synonyms = [observation("dropsy"), observation("edema")]
    assert run("E16", "link_observations", observations=synonyms)["output"]["links"] == []


def test_timeline_keeps_undated_items_apart() -> None:
    late, early = observation("m", at="2026-02-01T00:00:00Z"), observation("m")
    undated = observation("m", at=None)
    out = run("E17", "build_timeline", observations=[late, undated, early])["output"]
    assert [x["observation_id"] for x in out["timeline"]] == [early["id"], late["id"]]
    assert [x["observation_id"] for x in out["undated"]] == [undated["id"]]


def test_change_is_exact_and_only_for_comparable_units() -> None:
    values = [
        observation("m", value=0.1, at="2026-01-01T00:00:00Z"),
        observation("m", value=0.3, at="2026-01-02T00:00:00Z"),
        observation("m", value=5.0, ucum="mmol/L", at="2026-01-03T00:00:00Z"),
        observation("m", value=6.0, ucum=None, at="2026-01-04T00:00:00Z"),
    ]
    (series,) = run("E17", "compare_series", observations=values)["output"]["series"]
    first, mixed, unknown = series["changes"]
    assert first["comparable"] and first["absolute_change"] == 0.2
    assert first["relative_change"] == 2.0 and first["days"] == 1
    assert mixed["reason"] == "DIFFERENT_UNITS" and mixed["absolute_change"] is None
    assert unknown["reason"] == "UNIT_NOT_NORMALIZED" and unknown["absolute_change"] is None


def test_evidence_trace_reaches_sources_and_refuses_gaps() -> None:
    a = observation("marker")
    payload = literature([a])
    claim = payload.pop("claims")[0]
    result = run("E21", "evidence_trace", claim=claim, observations=[a], **payload)
    steps = result["output"]["trace"]
    assert [s["type"] for s in steps] == ["claim", "observation", "citation"]
    assert steps[2]["quote_found"] is True
    missing = run("E21", "evidence_trace", claim=claim, observations=[], **payload)
    assert codes(missing) == {"NOT_FOUND"}
    other = claim | {"workspace_id": str(uuid4())}
    assert codes(run("E21", "evidence_trace", claim=other)) == {"VALIDATION_FAILED"}


def test_no_saliency_map_is_ever_produced() -> None:
    assert codes(run("E21", "saliency_map", artifacts=[uuid4()])) == {"MODEL_UNAVAILABLE"}
    services = Services(model_client=ModelServiceClient())
    result = run("E21", "saliency_map", services, artifacts=[uuid4()])
    assert codes(result) == {"ENGINE_UNAVAILABLE"} and result["output"] is None
