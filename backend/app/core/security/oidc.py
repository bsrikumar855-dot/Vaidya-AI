"""OIDC Authorization Code with PKCE, backed by the configured provider's JWKS."""

import base64
import hashlib
import secrets
from dataclasses import dataclass
from typing import Self
from urllib.parse import quote_plus, urlencode, urlsplit

import httpx
import jwt
from pydantic import BaseModel, Field

from app.config.settings import AppEnv, Settings
from app.core.exceptions.errors import AppError
from vaidya_contracts.models import ErrorCode


def oidc_unavailable() -> AppError:
    return AppError(503, ErrorCode.DEPENDENCY_UNAVAILABLE, "The identity provider is unavailable.")


def invalid_identity() -> AppError:
    return AppError(
        401, ErrorCode.UNAUTHENTICATED, "The identity provider could not verify sign-in."
    )


class Discovery(BaseModel):
    issuer: str
    authorization_endpoint: str
    token_endpoint: str
    jwks_uri: str
    token_endpoint_auth_methods_supported: list[str] = Field(
        default_factory=lambda: ["client_secret_basic"]
    )


class TokenResponse(BaseModel):
    id_token: str = Field(min_length=1, max_length=16384)


class JwkSet(BaseModel):
    keys: list[dict[str, object]]


@dataclass(frozen=True, slots=True)
class LoginAttempt:
    state: str
    nonce: str
    verifier: str

    @classmethod
    def create(cls) -> Self:
        return cls(secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(48))

    def authorization_url(self, endpoint: str, *, client_id: str, redirect_uri: str) -> str:
        digest = hashlib.sha256(self.verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        query = urlencode(
            {
                "response_type": "code",
                "client_id": client_id,
                "redirect_uri": redirect_uri,
                "scope": "openid profile email",
                "state": self.state,
                "nonce": self.nonce,
                "code_challenge": challenge,
                "code_challenge_method": "S256",
            }
        )
        separator = "&" if urlsplit(endpoint).query else "?"
        return f"{endpoint}{separator}{query}"


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    issuer: str
    subject: str
    email: str | None
    display_name: str | None


def _profile_string(value: object, limit: int) -> str | None:
    if isinstance(value, str) and 0 < len(value) <= limit and value.isprintable():
        return value
    return None


def verify_identity(
    token: str, jwks: JwkSet, *, issuer: str, client_id: str, nonce: str
) -> VerifiedIdentity:
    try:
        kid = jwt.get_unverified_header(token).get("kid")
        if not isinstance(kid, str) or not kid:
            raise invalid_identity()
        keys = [
            key
            for key in jwks.keys
            if key.get("kid") == kid
            and key.get("kty") == "RSA"
            and key.get("use", "sig") == "sig"
            and key.get("alg", "RS256") == "RS256"
        ]
        if len(keys) != 1:
            raise invalid_identity()
        key = jwt.PyJWK.from_dict(keys[0], algorithm="RS256")
        claims = jwt.decode(
            token,
            key,
            algorithms=["RS256"],
            issuer=issuer,
            audience=client_id,
            options={
                "require": ["exp", "iat", "iss", "sub", "aud", "nonce"],
                "enforce_minimum_key_length": True,
            },
        )
    except (jwt.PyJWTError, OverflowError, TypeError, ValueError):
        raise invalid_identity() from None
    audience = claims["aud"]
    if ((isinstance(audience, list) and len(audience) > 1) or "azp" in claims) and (
        claims.get("azp") != client_id
    ):
        raise invalid_identity()
    subject = _profile_string(claims["sub"], 255)
    if not subject or claims["nonce"] != nonce:
        raise invalid_identity()
    email = (
        _profile_string(claims.get("email"), 320) if claims.get("email_verified") is True else None
    )
    return VerifiedIdentity(issuer, subject, email, _profile_string(claims.get("name"), 200))


class OidcProvider:
    def __init__(self, settings: Settings) -> None:
        if (
            not settings.oidc_issuer
            or not settings.oidc_client_id
            or not settings.oidc_redirect_uri
        ):
            raise oidc_unavailable()
        self.issuer = settings.oidc_issuer
        self.discovery_base = settings.oidc_discovery_base_url or self.issuer
        self.client_id = settings.oidc_client_id
        self.client_secret = settings.oidc_client_secret
        self.redirect_uri = settings.oidc_redirect_uri
        self.secure_only = settings.app_env is AppEnv.PRODUCTION
        self.timeout = settings.readiness_timeout_seconds

    def _client(self) -> httpx.Client:
        return httpx.Client(timeout=self.timeout, trust_env=False)

    def _discover(self, http: httpx.Client) -> Discovery:
        response = http.get(f"{self.discovery_base.rstrip('/')}/.well-known/openid-configuration")
        response.raise_for_status()
        metadata = Discovery.model_validate(response.json())
        if metadata.issuer != self.issuer:
            raise oidc_unavailable()
        for endpoint in (
            metadata.authorization_endpoint,
            metadata.token_endpoint,
            metadata.jwks_uri,
        ):
            url = urlsplit(endpoint)
            allowed_schemes = ("https",) if self.secure_only else ("http", "https")
            if (
                url.scheme not in allowed_schemes
                or not url.hostname
                or url.username is not None
                or url.fragment
            ):
                raise oidc_unavailable()
        return metadata

    def authorization_url(self, attempt: LoginAttempt) -> str:
        try:
            with self._client() as http:
                metadata = self._discover(http)
        except (httpx.HTTPError, ValueError):
            raise oidc_unavailable() from None
        return attempt.authorization_url(
            metadata.authorization_endpoint,
            client_id=self.client_id,
            redirect_uri=self.redirect_uri,
        )

    def exchange(self, code: str, *, verifier: str, nonce: str) -> VerifiedIdentity:
        try:
            with self._client() as http:
                metadata = self._discover(http)
                data = {
                    "grant_type": "authorization_code",
                    "code": code,
                    "code_verifier": verifier,
                    "redirect_uri": self.redirect_uri,
                    "client_id": self.client_id,
                }
                auth = None
                if self.client_secret:
                    secret = self.client_secret.get_secret_value()
                    if "client_secret_basic" in metadata.token_endpoint_auth_methods_supported:
                        auth = httpx.BasicAuth(quote_plus(self.client_id), quote_plus(secret))
                    elif "client_secret_post" in metadata.token_endpoint_auth_methods_supported:
                        data["client_secret"] = secret
                    else:
                        raise oidc_unavailable()
                response = (
                    http.post(metadata.token_endpoint, data=data, auth=auth)
                    if auth
                    else http.post(metadata.token_endpoint, data=data)
                )
                if response.status_code == 400:
                    raise invalid_identity()
                response.raise_for_status()
                token = TokenResponse.model_validate(response.json())
                keys = http.get(metadata.jwks_uri)
                keys.raise_for_status()
                jwks = JwkSet.model_validate(keys.json())
        except (httpx.HTTPError, ValueError):
            raise oidc_unavailable() from None
        return verify_identity(
            token.id_token, jwks, issuer=self.issuer, client_id=self.client_id, nonce=nonce
        )
