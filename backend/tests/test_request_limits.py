import os
import secrets
from datetime import timedelta
from hashlib import sha256
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app.config.settings import Settings
from app.core.request_limits import GENERAL_BODY_BYTES
from app.database import WorkspaceMember
from app.database.models import utcnow
from app.main import create_app
from app.repositories.identity import new_session
from backend.tests.test_migrations import empty as empty
from backend.tests.test_migrations import engine as engine
from backend.tests.test_migrations import needs_database
from backend.tests.test_migrations import tenants as tenants

TEST_REDIS_URL = os.getenv("TEST_REDIS_URL")


def test_large_json_is_rejected_before_api_validation() -> None:
    with TestClient(create_app(Settings(app_env="test"))) as client:
        response = client.post(
            "/api/v1/workspaces",
            content=b"x" * (GENERAL_BODY_BYTES + 1),
            headers={"content-type": "application/json"},
        )
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"
    assert response.headers["x-correlation-id"] == response.json()["error"]["correlation_id"]


def test_body_limit_counts_chunks_even_without_content_length() -> None:
    chunks = (b"x" * GENERAL_BODY_BYTES, b"y")
    with TestClient(create_app(Settings(app_env="test"))) as client:
        response = client.post("/api/v1/workspaces", content=iter(chunks))
    assert response.status_code == 413


def test_login_stops_when_configured_limiter_is_unreachable() -> None:
    settings = Settings(app_env="test", redis_url="redis://127.0.0.1:1/0")
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/auth/login", follow_redirects=False)
        assert client.get("/api/v1/health/live").status_code == 200
    assert response.status_code == 503
    assert response.json()["error"]["message"] == "Request limits are unavailable."


@pytest.mark.integration
@pytest.mark.skipif(not TEST_REDIS_URL, reason="Requires disposable Redis")
def test_login_limits_persist_across_api_instances() -> None:
    settings = Settings(app_env="test", redis_url=TEST_REDIS_URL, login_requests_per_minute=1)
    address = (f"fixture-{uuid4()}", 5000)
    with (
        TestClient(create_app(settings), client=address) as origin,
        TestClient(create_app(settings), client=address) as other_instance,
    ):
        first = origin.get("/api/v1/auth/login", follow_redirects=False)
        assert first.status_code == 503  # The login reached its unconfigured database.
        limited = other_instance.get("/api/v1/auth/login", follow_redirects=False)
        assert limited.status_code == 429
        assert limited.json()["error"]["code"] == "RATE_LIMITED"
        assert 1 <= int(limited.headers["retry-after"]) <= 60
        assert (
            other_instance.get("/api/v1/auth/callback", follow_redirects=False).status_code == 503
        )


@pytest.mark.integration
@needs_database
@pytest.mark.skipif(not TEST_REDIS_URL, reason="Requires disposable Redis")
def test_workspace_budget_is_shared_only_by_active_members(
    engine: Engine, tenants: dict[str, UUID]
) -> None:
    workspace = tenants["ws_a"]
    actors = (tenants["user_a"], tenants["user_b"])
    tokens = [secrets.token_urlsafe(32) for _ in actors]
    with Session(engine) as db, db.begin():
        for actor, token in zip(actors, tokens, strict=True):
            new_session(
                db,
                user_id=actor,
                token_hash=sha256(f"session:{token}".encode()).hexdigest(),
                expires_at=utcnow() + timedelta(minutes=5),
            )
    runtime = engine.url.update_query_dict({"options": "-c role=vaidya_app"})
    settings = Settings(
        app_env="test",
        database_url=runtime.render_as_string(hide_password=False),
        redis_url=TEST_REDIS_URL,
        workspace_requests_per_minute=1,
        user_requests_per_minute=5,
    )
    path = f"/api/v1/workspaces/{workspace}"
    with TestClient(create_app(settings), base_url="https://test.invalid") as client:
        client.cookies.set("vaidya_session", tokens[1])
        assert client.get(path).status_code == 404
        client.cookies.set("vaidya_session", tokens[0])
        assert client.get(path).status_code == 200
        with Session(engine) as db, db.begin():
            db.add(
                WorkspaceMember(
                    workspace_id=workspace,
                    user_id=actors[1],
                    roles=["viewer"],
                    status="ACTIVE",
                )
            )
        client.cookies.set("vaidya_session", tokens[1])
        limited = client.get(path)
        assert limited.status_code == 429
        assert "retry-after" in limited.headers
        for _ in range(3):
            assert client.get("/api/v1/auth/session").status_code == 200
        assert client.get("/api/v1/auth/session").status_code == 429
