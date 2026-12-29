from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from model_service.app.main import create_app
from model_service.app.registry import load_manifests
from vaidya_contracts import ContractError
from vaidya_contracts.models import ModelManifestAvailability

api = TestClient(create_app())


def test_no_manifest_claims_availability() -> None:
    manifests = load_manifests()
    assert manifests
    assert all(m.availability is ModelManifestAvailability.UNAVAILABLE for m in manifests)


def test_inference_without_checkpoint_is_an_explicit_error() -> None:
    model_id = api.get("/v1/models").json()[0]["model_id"]
    response = api.post(f"/v1/models/{model_id}/infer")
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "MODEL_UNAVAILABLE"


def test_unknown_model_is_not_found() -> None:
    assert api.post("/v1/models/nope/infer").status_code == 404


def test_invalid_manifest_stops_startup(tmp_path: Path) -> None:
    (tmp_path / "bad.yaml").write_text("model_id: x\navailability: AVAILABLE\n")
    with pytest.raises(ContractError):
        load_manifests(tmp_path)
