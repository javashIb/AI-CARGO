"""Application configuration, loaded from the environment.

Every setting has a development default so `docker compose up` works with no
`.env` file present. Production overrides come from `.env.prod` (see P13).
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-backed settings. Field names map case-insensitively to env vars."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- core ---
    app_name: str = "YUKAI API"
    api_v1_prefix: str = "/api/v1"
    debug: bool = True

    # --- infrastructure ---
    database_url: str = "postgresql+asyncpg://yukai:yukai@postgres:5432/yukai"
    redis_url: str = "redis://redis:6379/0"

    # --- auth ---
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30

    # --- demo ---
    # When true the OTP is always 000000 and is returned in the response body.
    demo_mode: bool = True

    # --- cors ---
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS origins as a list; the env var is a comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()


settings = get_settings()
