"""Locally generated token fixtures exercise the OIDC verifier without a provider."""

import base64
import hashlib
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

import httpx
import jwt
import pytest
from alembic import command
from alembic.config import Config
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import update
from sqlalchemy.engine import make_url

from app.api.dependencies import SESSION_COOKIE
from app.api.v1.identity import LOGIN_COOKIE
from app.config.settings import Settings
from app.core.exceptions.errors import AppError
from app.core.security.oidc import JwkSet, LoginAttempt, OidcProvider, verify_identity
from app.database import build_engine
from app.database.models import AuthSession
from app.main import create_app

ISSUER = "https://identity.example.test"
CLIENT = "research-test"
NONCE = "fixture-login-attempt"
KEY_ID = "test-fixture-key"
SigningFixture = tuple[rsa.RSAPrivateKey, JwkSet]


@pytest.fixture(scope="module")
def keys() -> SigningFixture:
    signing = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_key = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing.public_key()))
    public_key.update({"kid": KEY_ID, "use": "sig", "alg": "RS256"})
    return signing, JwkSet(keys=[public_key])


def claims() -> dict[str, object]:
    now = datetime.now(UTC)
    return {
        "iss": ISSUER,
        "aud": CLIENT,
        "sub": "synthetic-user",
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "nonce": NONCE,
        "name": "Synthetic Researcher",
        "email": "synthetic@example.test",
        "email_verified": True,
    }


def test_pkce_authorization_binds_login_attempt() -> None:
    attempt = LoginAttempt.create()
    url = attempt.authorization_url(
        "https://identity.example.test/auth",
        client_id=CLIENT,
        redirect_uri="https://app.example.test/api/v1/auth/callback",
    )
    params = parse_qs(urlsplit(url).query)
    assert params["code_challenge_method"] == ["S256"]
    assert params["state"] == [attempt.state]
    assert params["nonce"] == [attempt.nonce]
    assert params["response_type"] == ["code"]
    challenge = base64.urlsafe_b64decode(params["code_challenge"][0] + "=")
    assert challenge == hashlib.sha256(attempt.verifier.encode("ascii")).digest()
    assert "code_verifier" not in params


def test_valid_jwks_token_resolves_provider_identity(keys: SigningFixture) -> None:
    signing, jwks = keys
    token = jwt.encode(claims(), signing, algorithm="RS256", headers={"kid": KEY_ID})
    identity = verify_identity(token, jwks, issuer=ISSUER, client_id=CLIENT, nonce=NONCE)
    assert identity.subject == "synthetic-user"
    assert identity.email == "synthetic@example.test"


@pytest.mark.parametrize(
    "override",
    [
        {"exp": datetime.now(UTC) - timedelta(hours=1)},
        {"iss": "https://wrong-issuer.example.test"},
        {"aud": "wrong-client"},
        {"nonce": "wrong-login-attempt"},
        {"aud": [CLIENT, "other-client"]},
        {"azp": "other-client"},
    ],
)
def test_rejects_id_token_with_incorrect_claims(
    keys: SigningFixture, override: dict[str, object]
) -> None:
    signing, jwks = keys
    token = jwt.encode(claims() | override, signing, algorithm="RS256", headers={"kid": KEY_ID})
    with pytest.raises(AppError) as error:
        verify_identity(token, jwks, issuer=ISSUER, client_id=CLIENT, nonce=NONCE)
    assert error.value.status == 401


def test_rejects_id_token_signed_by_a_different_key(keys: SigningFixture) -> None:
    _, jwks = keys
    other_signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    token = jwt.encode(claims(), other_signing_key, algorithm="RS256", headers={"kid": KEY_ID})
    with pytest.raises(AppError) as error:
        verify_identity(token, jwks, issuer=ISSUER, client_id=CLIENT, nonce=NONCE)
    assert error.value.status == 401


def test_no_session_is_unauthenticated_even_without_database() -> None:
    with TestClient(create_app(Settings())) as client:
        for response in (client.get("/api/v1/auth/session"), client.delete("/api/v1/auth/session")):
            assert response.status_code == 401
            assert response.json()["error"]["code"] == "UNAUTHENTICATED"
        login = client.get("/api/v1/auth/login", follow_redirects=False)
        assert login.status_code == 503
        assert login.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"


@pytest.mark.integration
def test_login_state_csrf_and_revocation_on_postgres(
    keys: SigningFixture, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercise the route, signature verifier, SQL transaction and app role with an OIDC HTTP fixture."""
    database_url = os.environ.get("TEST_DATABASE_URL")
    if not database_url:
        pytest.skip("TEST_DATABASE_URL is not set")
    monkeypatch.setenv("DATABASE_URL", database_url)
    command.upgrade(Config(Path(__file__).parents[1] / "alembic.ini"), "head")
    app_url = make_url(database_url).update_query_dict({"options": "-c role=vaidya_app"})
    redis_url = os.environ.get("TEST_REDIS_URL")
    app = create_app(
        Settings(
            app_env="test",
            database_url=SecretStr(app_url.render_as_string(hide_password=False)),
            redis_url=SecretStr(redis_url) if redis_url else None,
            oidc_issuer=ISSUER,
            oidc_client_id=CLIENT,
            oidc_redirect_uri="https://app.example.test/api/v1/auth/callback",
            oidc_return_url="https://app.example.test/onboarding",
        )
    )
    signing, jwks = keys
    params: dict[str, list[str]] = {}
    exchanges = 0

    def provider(request: httpx.Request) -> httpx.Response:
        nonlocal exchanges
        if request.url.path == "/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "authorization_endpoint": f"{ISSUER}/authorize",
                    "token_endpoint": f"{ISSUER}/token",
                    "jwks_uri": f"{ISSUER}/keys",
                },
            )
        if request.url.path == "/keys":
            return httpx.Response(200, json=jwks.model_dump())
        assert request.url.path == "/token"
        assert request.method == "POST"
        data = parse_qs(request.content.decode("ascii"))
        assert data["code"] == ["fixture-code"]
        assert data["client_id"] == [CLIENT]
        digest = hashlib.sha256(data["code_verifier"][0].encode("ascii")).digest()
        assert params["code_challenge"] == [
            base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
        ]
        exchanges += 1
        token = jwt.encode(
            claims() | {"nonce": params["nonce"][0]},
            signing,
            algorithm="RS256",
            headers={"kid": KEY_ID},
        )
        return httpx.Response(200, json={"id_token": token})

    monkeypatch.setattr(
        OidcProvider, "_client", lambda _: httpx.Client(transport=httpx.MockTransport(provider))
    )
    with TestClient(app, base_url="https://app.example.test", follow_redirects=False) as client:
        login = client.get("/api/v1/auth/login")
        assert login.status_code == 303
        assert {"secure", "httponly", "samesite=lax"} <= {
            part.strip().lower() for part in login.headers["set-cookie"].split(";")
        }
        params = parse_qs(urlsplit(login.headers["location"]).query)
        state = params["state"][0]
        callback = "/api/v1/auth/callback"
        wrong_state = client.get(callback, params={"code": "fixture-code", "state": "incorrect"})
        assert wrong_state.status_code == 400
        assert exchanges == 0
        result = client.get(callback, params={"code": "fixture-code", "state": state})
        assert result.status_code == 303
        assert result.headers["location"] == "https://app.example.test/onboarding"
        assert exchanges == 1
        session_token = client.cookies[SESSION_COOKIE]
        client.cookies.set(LOGIN_COOKIE, state, path=callback, domain="app.example.test")
        replay = client.get(callback, params={"code": "fixture-code", "state": state})
        assert replay.status_code == 400
        assert exchanges == 1
        current = client.get("/api/v1/auth/session")
        assert current.status_code == 200
        session = current.json()
        assert session["display_name"] == "Synthetic Researcher"
        assert session["csrf_token"] != session_token
        assert "email" not in session
        assert client.delete("/api/v1/auth/session").status_code == 403
        signed_out = client.delete(
            "/api/v1/auth/session", headers={"X-CSRF-Token": session["csrf_token"]}
        )
        assert signed_out.status_code == 204
        assert SESSION_COOKIE not in client.cookies
        client.cookies.set(SESSION_COOKIE, session_token, domain="app.example.test")
        assert client.get("/api/v1/auth/session").status_code == 401
        repeat_login = client.get("/api/v1/auth/login")
        assert repeat_login.status_code == 303
        params = parse_qs(urlsplit(repeat_login.headers["location"]).query)
        repeat = client.get(callback, params={"code": "fixture-code", "state": params["state"][0]})
        assert repeat.status_code == 303
        engine = build_engine(database_url)
        try:
            with engine.begin() as connection:
                connection.execute(
                    update(AuthSession)
                    .where(AuthSession.user_id == UUID(session["user_id"]))
                    .values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
                )
        finally:
            engine.dispose()
        assert client.get("/api/v1/auth/session").status_code == 401
