from functools import lru_cache

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://widget_app@localhost:55432/widget_platform"
    jwt_secret: SecretStr
    access_token_minutes: int = Field(default=30, ge=1, le=1440)
    jwt_issuer: str = "flyrank-widget-platform"
    jwt_audience: str = "widget-admin"

    @field_validator("jwt_secret")
    @classmethod
    def strong_secret(cls, value: SecretStr) -> SecretStr:
        secret = value.get_secret_value()
        if len(secret.encode()) < 32 or secret.startswith("GENERATE_"):
            raise ValueError("JWT_SECRET debe ser generado y tener al menos 32 bytes")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
