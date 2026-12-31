import json
import logging
import uuid
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.v1 import platform
from app.config.settings import Settings
from app.core.telemetry.logging import JsonFormatter
from app.domain.modules import MODULES
from app.main import create_app
from vaidya_contracts.models import ErrorCode

ROOT = Path(__file__).parents[2]


def client(**env: object) -> TestClient:
    return TestClient(create_app(Settings(app_env="test", **env)), raise_server_exceptions=False)


def test_liveness_needs_no_dependency() -> None:
    response = client().get("/api/v1/health/live")
    assert (response.status_code, response.json()) == (200, {"status": "ok"})


def test_readiness_reports_missing_configuration() -> None:
    response = client().get("/api/v1/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert {c["name"]: c["status"] for c in body["checks"]} == dict.fromkeys(
        ("postgresql", "redis", "qdrant", "object_storage", "model_service"), "not_configured"
    )


def test_readiness_failure_hides_connection_details() -> None:
    response = client(
        database_url="postgresql+psycopg://user:hunter2@127.0.0.1:1/x",
        redis_url="redis://:hunter2@127.0.0.1:1/0",
        qdrant_url="http://127.0.0.1:1",
    ).get("/api/v1/health/ready")
    assert response.status_code == 503
    assert [c["status"] for c in response.json()["checks"]][:3] == ["failed"] * 3
    assert "hunter2" not in response.text and "127.0.0.1" not in response.text


def test_capabilities_report_readiness_without_enabling_execution() -> None:
    body = client().get("/api/v1/capabilities").json()
    kinds = [c["kind"] for c in body["capabilities"]]
    assert (kinds.count("module"), kinds.count("engine"), kinds.count("agent")) == (12, 24, 8)
    assert not any(c["available"] for c in body["capabilities"])
    assert all(c["reason"] for c in body["capabilities"])
    by_id = {c["id"]: c for c in body["capabilities"]}
    assert by_id["E01"]["status"] == "PARTIAL"
    assert by_id["E01"]["reason"].startswith("0 of ")
    assert "Platform execution is not enabled." in by_id["E01"]["reason"]
    assert not by_id["E22"]["reason"].startswith("0 of ")
    assert "operations ready" in by_id["E22"]["reason"]
    assert "Platform execution is not enabled." in by_id["E22"]["reason"]
    assert "not a validated diagnostic system" in body["disclaimer"]


def test_unreachable_model_service_lists_no_models() -> None:
    body = client(model_service_url="http://127.0.0.1:1").get("/api/v1/capabilities").json()
    assert not [c for c in body["capabilities"] if c["kind"] == "model"]


def test_module_names_match_the_requirement_register() -> None:
    register = yaml.safe_load((ROOT / "docs/product/requirements.yaml").read_text())
    assert {m.id: m.name for m in MODULES} == register["modules"]


def test_correlation_id_is_kept_when_valid_and_replaced_when_not() -> None:
    api, given = client(), str(uuid.uuid4())
    path = "/api/v1/health/live"
    assert api.get(path, headers={"X-Correlation-ID": given}).headers["x-correlation-id"] == given
    replaced = api.get(path, headers={"X-Correlation-ID": 'x"} injected'}).headers[
        "x-correlation-id"
    ]
    assert uuid.UUID(replaced)


def test_unknown_route_uses_the_error_envelope() -> None:
    response = client().get("/api/v1/cases")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == ErrorCode.NOT_FOUND
    assert error["correlation_id"] == response.headers["x-correlation-id"]


def test_unhandled_error_is_enveloped_and_not_leaked(monkeypatch: pytest.MonkeyPatch) -> None:
    async def boom(*_: object) -> None:
        raise RuntimeError("secret detail")

    monkeypatch.setattr(platform, "get_capabilities", boom)
    response = client().get("/api/v1/capabilities")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret detail" not in response.text
    assert response.headers["x-correlation-id"]


def test_cors_allows_only_configured_origins() -> None:
    api = client(cors_allowed_origins=["http://localhost:3000"])
    path = "/api/v1/health/live"
    allowed = api.get(path, headers={"Origin": "http://localhost:3000"})
    refused = api.get(path, headers={"Origin": "https://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in refused.headers


@pytest.mark.parametrize(
    "env",
    [
        {"cors_allowed_origins": ["*"]},
        {"database_url": "sqlite:///x"},
        {"app_env": "production"},
        {
            "app_env": "production",
            "database_url": "postgresql+psycopg://u:p@h/d",
            "redis_url": "redis://cache.invalid",
            "cors_allowed_origins": ["http://insecure.example"],
        },
        {
            "app_env": "production",
            "database_url": "postgresql+psycopg://u:p@localhost/d",
            "redis_url": "redis://cache.invalid",
            "cors_allowed_origins": ["https://app.example"],
        },
        {"log_level": "LOUD"},
    ],
)
def test_unsafe_configuration_is_rejected(env: dict) -> None:
    with pytest.raises(ValidationError):
        Settings(**env)


def test_production_hides_api_docs() -> None:
    settings = Settings(
        app_env="production",
        database_url="postgresql+psycopg://u:p@db.invalid/d",
        redis_url="redis://cache.invalid",
        cors_allowed_origins=["https://app.example"],
    )
    api = TestClient(create_app(settings))
    assert api.get("/api/v1/openapi.json").status_code == 404
    assert api.get("/api/v1/docs").status_code == 404


def test_cors_preflight_allows_the_documented_write_headers() -> None:
    response = client().options(
        "/api/v1/health/live",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "If-Match, X-CSRF-Token, Idempotency-Key",
        },
    )
    assert response.status_code == 200


def test_logged_exceptions_omit_the_message() -> None:
    try:
        raise ValueError("clinical text")
    except ValueError as exc:
        info = (type(exc), exc, exc.__traceback__)
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "failed", (), info)
    entry = json.loads(JsonFormatter().format(record))
    assert entry["exception"] == "ValueError"
    assert "clinical text" not in json.dumps(entry)
