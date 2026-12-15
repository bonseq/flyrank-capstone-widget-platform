from functools import lru_cache
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://widget_app@localhost:55432/widget_platform"
    jwt_secret: SecretStr
    access_token_minutes: int = Field(default=30, ge=1, le=1440)
    jwt_issuer: str = "flyrank-widget-platform"
    jwt_audience: str = "widget-admin"
    public_base_url: str = "http://localhost:8000"
    demo_port: int = Field(default=5500, ge=1, le=65535)
    max_body_bytes: int = Field(default=32768, ge=1024, le=1048576)
    rate_limit_requests: int = Field(default=20, ge=1, le=10000)
    rate_limit_window_seconds: int = Field(default=60, ge=1, le=3600)
    geo_mode: Literal["mock", "real"] = "mock"
    geo_mock_a_down: bool = False
    geo_mock_b_down: bool = False
    geo_timeout_seconds: float = Field(default=1.5, ge=0.1, le=5)
    notification_mode: Literal["console", "fail"] = "console"
    job_max_attempts: int = Field(default=3, ge=1, le=10)
    job_backoff_seconds: int = Field(default=5, ge=1, le=3600)
    job_lease_seconds: int = Field(default=60, ge=10, le=3600)
    worker_poll_seconds: float = Field(default=1, ge=0.1, le=60)

    @field_validator("public_base_url")
    @classmethod
    def valid_public_url(cls, value: str) -> str:
        url = urlsplit(value)
        if (
            url.scheme not in {"http", "https"}
            or not url.hostname
            or url.username
            or url.password
            or url.query
            or url.fragment
            or url.path not in {"", "/"}
        ):
            raise ValueError(
                "PUBLIC_BASE_URL must be an HTTP(S) origin without a path or credentials"
            )
        return value.rstrip("/")

    @field_validator("jwt_secret")
    @classmethod
    def strong_secret(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if len(secret.encode()) < 32 or secret.startswith("GENERATE_"):
            raise ValueError("JWT_SECRET must be generated and contain at least 32 bytes")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
