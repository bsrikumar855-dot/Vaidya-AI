"""Environment configuration. Invalid or unsafe combinations stop the process at startup."""

from enum import StrEnum
from functools import lru_cache
from typing import Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppEnv(StrEnum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    # hide_input_in_errors keeps connection strings out of startup error messages.
    model_config = SettingsConfigDict(extra="ignore", hide_input_in_errors=True)

    app_env: AppEnv = AppEnv.DEVELOPMENT
    log_level: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR)$")

    # Unset means "not configured" and is reported as such by readiness.
    database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    login_requests_per_minute: int = Field(default=60, ge=1, le=10000)
    user_requests_per_minute: int = Field(default=300, ge=1, le=100000)
    workspace_requests_per_minute: int = Field(default=1800, ge=1, le=1000000)
    qdrant_url: str | None = None
    s3_endpoint_url: str | None = None
    s3_bucket: str = Field(
        default="vaidya-artifacts",
        min_length=3,
        max_length=63,
        pattern=r"^[a-z0-9][a-z0-9-]+[a-z0-9]$",
    )
    s3_access_key_id: SecretStr | None = None
    s3_secret_access_key: SecretStr | None = None
    clamd_host: str | None = None
    clamd_port: int = Field(default=3310, ge=1, le=65535)
    clamd_timeout_seconds: int = Field(default=30, ge=1, le=90)
    model_service_url: str | None = None

    cors_allowed_origins: list[str] = ["http://localhost:3000"]
    readiness_timeout_seconds: float = Field(default=2.0, gt=0, le=10)

    oidc_issuer: str | None = Field(default=None, max_length=255)
    oidc_discovery_base_url: str | None = None
    oidc_client_id: str | None = None
    oidc_client_secret: SecretStr | None = None
    oidc_redirect_uri: str | None = None
    oidc_return_url: str = "http://localhost:3000/onboarding"
    session_lifetime_seconds: int = Field(default=28800, ge=60, le=86400)

    @model_validator(mode="before")
    @classmethod
    def _blank_is_unset(cls, data: object) -> object:
        # Compose passes unset optional variables as empty strings.
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if v != ""}
        return data

    @model_validator(mode="after")
    def _reject_unsafe_configuration(self) -> Self:
        if "*" in self.cors_allowed_origins:
            raise ValueError("CORS_ALLOWED_ORIGINS must list explicit origins")
        url = self.database_url.get_secret_value() if self.database_url else None
        if url and not url.startswith("postgresql+psycopg://"):
            raise ValueError("DATABASE_URL must start with postgresql+psycopg://")
        if bool(self.s3_access_key_id) != bool(self.s3_secret_access_key):
            raise ValueError("Configure both S3 credential settings together")
        if self.s3_endpoint_url:
            endpoint = urlsplit(self.s3_endpoint_url)
            schemes = ("https",) if self.app_env is AppEnv.PRODUCTION else ("http", "https")
            if (
                endpoint.scheme not in schemes
                or not endpoint.hostname
                or endpoint.username is not None
                or endpoint.query
                or endpoint.fragment
                or endpoint.path not in ("", "/")
            ):
                raise ValueError("S3_ENDPOINT_URL must be a trusted HTTP(S) origin")
        oidc_fields = (self.oidc_issuer, self.oidc_client_id, self.oidc_redirect_uri)
        if any(oidc_fields) and not all(oidc_fields):
            raise ValueError("OIDC requires issuer, client ID and redirect URI")
        if self.oidc_issuer:
            for oidc_url in (
                self.oidc_issuer,
                self.oidc_discovery_base_url,
                self.oidc_redirect_uri,
                self.oidc_return_url,
            ):
                if oidc_url:
                    parsed = urlsplit(oidc_url)
                    allowed_schemes = (
                        ("https",) if self.app_env is AppEnv.PRODUCTION else ("http", "https")
                    )
                    if (
                        parsed.scheme not in allowed_schemes
                        or not parsed.hostname
                        or parsed.username is not None
                        or parsed.query
                        or parsed.fragment
                    ):
                        raise ValueError(
                            "OIDC URLs must be absolute HTTP(S) URLs without credentials, query or fragment"
                        )
            if urlsplit(self.oidc_redirect_uri or "").path != "/api/v1/auth/callback":
                raise ValueError("OIDC_REDIRECT_URI must point to /api/v1/auth/callback")
            if self.app_env is AppEnv.PRODUCTION and self.oidc_client_secret is None:
                raise ValueError("Production OIDC requires a confidential client")
        if self.app_env is AppEnv.PRODUCTION:
            missing = [n for n in ("database_url", "redis_url") if getattr(self, n) is None]
            if missing:
                raise ValueError(f"production requires {', '.join(missing).upper()}")
            for name in ("database_url", "redis_url"):
                host = urlsplit(getattr(self, name).get_secret_value()).hostname
                if host in (None, "localhost", "127.0.0.1", "::1", "postgres", "redis"):
                    raise ValueError(f"production {name.upper()} points at a development host")
            if any(not o.startswith("https://") for o in self.cors_allowed_origins):
                raise ValueError("production CORS origins must use https")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
