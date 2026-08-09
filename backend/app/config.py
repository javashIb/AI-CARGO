"""Application configuration, loaded from the environment.

Every setting has a development default so `docker compose up` works with no
`.env` file present. Production overrides come from `.env.prod` (see P13).
"""

from __future__ import annotations

import os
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
    #: Optional. Without it the platform still works — match caching and the
    #: live-map channel simply degrade, which is the right trade on hosts that
    #: have no Redis.
    redis_url: str = "redis://redis:6379/0"

    #: True when running per-invocation (Vercel, Lambda) rather than as a
    #: long-lived server. Changes connection pooling and disables features that
    #: need a persistent process. Vercel sets VERCEL=1 automatically.
    serverless: bool = False

    # --- auth ---
    jwt_secret: str = "dev-secret-change-in-production"
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30

    # --- otp delivery ---
    #: Telegram Gateway API access token (gatewayapi.telegram.org → account
    #: settings). This is NOT a BotFather token and the two are not
    #: interchangeable: the Gateway delivers through Telegram's own
    #: "Verification Codes" service, which reaches any Telegram account without
    #: the recipient first starting a chat with a bot.
    #:
    #: Server-side only. It must never reach the mobile client — anyone holding
    #: it can send verification messages billed to this account.
    telegram_gateway_token: str = ""
    #: Optional verified sender username (without @) shown as the sender. Leave
    #: empty to use Telegram's default verification-codes sender.
    telegram_sender_username: str = ""
    #: Seconds Telegram keeps the verification message valid. Matched to the
    #: local OTP TTL so the message and the row expire together.
    telegram_code_ttl_seconds: int = 300

    # --- document storage ---
    #: Vercel Blob read-write token. Empty falls back to local disk, which is
    #: correct for docker-compose and wrong for serverless — a function's
    #: filesystem does not survive the invocation that wrote to it.
    blob_read_write_token: str = ""
    #: Where LocalStorage writes, relative to the working directory so it lands
    #: inside the container at /app/var/uploads and inside the repo in dev.
    #: Ignored when a blob token is configured.
    upload_dir: str = "var/uploads"
    #: 8 MB. Phone cameras produce 3–6 MB JPEGs and the app compresses before
    #: sending; this is the ceiling that stops a hostile client, not a target.
    max_upload_bytes: int = 8 * 1024 * 1024
    #: Absolute origin used to build URLs for locally stored files. Empty means
    #: same-origin relative URLs, which is right behind the Caddy proxy.
    public_base_url: str = ""

    # --- demo ---
    # When true the OTP is always 000000 and is returned in the response body.
    demo_mode: bool = True

    # --- cors ---
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS origins as a list; the env var is a comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


    def model_post_init(self, __context: object) -> None:
        """Infer serverless mode from the host, and normalise the database URL.

        Managed Postgres providers hand out `postgres://` or `postgresql://`
        URLs; SQLAlchemy needs the async driver named explicitly, and pasting
        the provider's string verbatim is the single most common way to get an
        unhelpful "dialect not found" on first deploy.
        """
        if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
            object.__setattr__(self, "serverless", True)

        url = self.database_url
        for prefix in ("postgresql+asyncpg://", "postgres+asyncpg://"):
            if url.startswith(prefix):
                return
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]
        else:
            return
        # Neon/Supabase append connection flags asyncpg does not accept as
        # query parameters; they belong in connect_args and are set in db.py.
        for flag in ("?sslmode=require", "&sslmode=require", "?ssl=true", "&ssl=true"):
            url = url.replace(flag, "")
        object.__setattr__(self, "database_url", url)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    return Settings()


settings = get_settings()
