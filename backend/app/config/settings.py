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
    qdrant_url: str | None = None
    s3_endpoint_url: str | None = None
    model_service_url: str | None = None

    cors_allowed_origins: list[str] = ["http://localhost:3000"]
    readiness_timeout_seconds: float = Field(default=2.0, gt=0, le=10)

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
