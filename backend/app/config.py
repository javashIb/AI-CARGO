"""Application configuration, loaded from the environment.

Every setting has a development default so `docker compose up` works with no
`.env` file present. Production overrides come from `.env.prod` (see P13).
"""

from __future__ import annotations

import os
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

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
    #: Off unless asked for. `debug` decides whether the refresh cookie is
    #: marked Secure, whether a 500 carries the exception text, and whether an
    #: OTP is written to the log — so defaulting it to true meant a deployment
    #: that simply never set it got the unsafe answer to all three.
    debug: bool = False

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
    #: When true the OTP is always 000000 and comes back in the response, the
    #: one-click persona login works, and /demo/reset will truncate and reseed
    #: the database without authentication. That is the right mode for a stage
    #: demo and a total authentication bypass anywhere else, so it is off
    #: unless explicitly switched on. Both compose files set it for dev.
    demo_mode: bool = False

    # --- cors ---
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        """CORS origins as a list; the env var is a comma-separated string."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_local_database(self) -> bool:
        """True when the database is a container or a laptop, not a provider.

        The distinction is what separates "developer machine" from "something
        real is deployed here", and it is what the safety audit keys off.
        """
        from urllib.parse import urlparse

        host = (urlparse(self.database_url).hostname or "").lower()
        return host in {"localhost", "127.0.0.1", "::1", "postgres", "db", "database"}

    @property
    def looks_deployed(self) -> bool:
        """A real deployment: serverless, or pointed at a managed database."""
        return self.serverless or not self.is_local_database

    def safety_warnings(self) -> list[str]:
        """Settings that are unsafe for a deployment people can reach.

        Returned rather than logged so the health endpoint can show them too:
        the most common way to ship a misconfiguration is to never see it,
        and a warning that only exists in a startup log nobody reads is the
        same as no warning at all.
        """
        problems: list[str] = []
        if not self.looks_deployed:
            return problems

        if self.demo_mode:
            problems.append(
                "DEMO_MODE is on: the OTP is always 000000 and returned in the "
                "response, /auth/demo signs in as any seeded persona, and "
                "/demo/reset truncates the database without authentication"
            )
        if self.debug:
            problems.append(
                "DEBUG is on: the refresh cookie is not marked Secure, 500s "
                "carry the exception text, and OTP codes are written to the log"
            )
        if "*" in self.cors_origin_list:
            problems.append(
                "CORS_ORIGINS contains '*', which cannot be combined with "
                "credentialed requests — name the web origin explicitly"
            )
        if self.cors_origin_list and all(
            o.startswith("http://localhost") or o.startswith("http://127.0.0.1")
            for o in self.cors_origin_list
        ):
            problems.append(
                "CORS_ORIGINS still points only at localhost; the deployed web "
                "app will be refused by the browser"
            )
        if self.serverless and not self.blob_read_write_token:
            problems.append(
                "No BLOB_READ_WRITE_TOKEN on a serverless host: uploaded "
                "documents are written to a filesystem that disappears with "
                "the invocation"
            )
        if not self.telegram_gateway_token and not self.demo_mode:
            problems.append(
                "No TELEGRAM_GATEWAY_TOKEN: one-time codes are generated but "
                "never delivered, so nobody can sign in"
            )
        return problems


    def model_post_init(self, __context: object) -> None:
        """Infer serverless mode from the host, and normalise the database URL.

        Managed Postgres providers hand out `postgres://` or `postgresql://`
        URLs; SQLAlchemy needs the async driver named explicitly, and pasting
        the provider's string verbatim is the single most common way to get an
        unhelpful "dialect not found" on first deploy.
        """
        if os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
            object.__setattr__(self, "serverless", True)

        object.__setattr__(self, "database_url", _normalise_database_url(self.database_url))


#: libpq connection flags that asyncpg does not accept as query parameters.
#: TLS is re-established from `db.tls_connect_args()`, which is the one place
#: that decides whether a host needs it.
#:
#: `channel_binding` is Neon's default and belongs here for the same reason as
#: `sslmode`: asyncpg has no such keyword, and leaving it on the URL makes the
#: driver reject the connection.
LIBPQ_ONLY_PARAMS = frozenset(
    {
        "sslmode",
        "ssl",
        "channel_binding",
        "sslcert",
        "sslkey",
        "sslrootcert",
        "sslcrl",
        "gssencmode",
    }
)


def _normalise_database_url(url: str) -> str:
    """Rewrite a provider's connection string into one asyncpg accepts.

    Parsed rather than string-replaced. The previous version deleted the
    literal `?sslmode=require`, which also deleted the `?` that began the
    query string — so a Neon URL ending
    `...?sslmode=require&channel_binding=require` collapsed into a *path* of
    `neondb&channel_binding=require`, and the connection failed with
    `InvalidCatalogNameError: database "neondb&channel_binding=require" does
    not exist`. The error named the database, so it read as a wrong database
    name rather than a mangled URL.

    Everything the driver does understand is preserved, so a pgbouncer
    endpoint's own parameters still reach it.
    """
    split = urlsplit(url)

    driver = {
        "postgres": "postgresql+asyncpg",
        "postgresql": "postgresql+asyncpg",
        "postgres+asyncpg": "postgres+asyncpg",
        "postgresql+asyncpg": "postgresql+asyncpg",
    }.get(split.scheme)
    if driver is None:
        # Some other dialect entirely; not ours to rewrite.
        return url

    # Keep every parameter the driver understands, drop only the libpq-only
    # ones. Applied even when the URL already names the async driver — writing
    # `postgresql+asyncpg://...?sslmode=require` by hand used to skip the
    # stripping entirely and fail on connect.
    kept = [
        (key, value)
        for key, value in parse_qsl(split.query, keep_blank_values=True)
        if key.lower() not in LIBPQ_ONLY_PARAMS
    ]

    return urlunsplit(
        (driver, split.netloc, split.path, urlencode(kept), split.fragment)
    )


#: The signing key shipped in the template. Anyone holding it can mint a token
#: for any user, including an admin, so it may never reach a deployment.
DEV_JWT_SECRET = "dev-secret-change-in-production"


class InsecureConfiguration(RuntimeError):
    """Raised when a deployment is configured in a way that cannot be allowed."""


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process-wide settings singleton.

    Refuses to hand back settings that carry the development signing key into
    a deployment. This is the one check that fails closed rather than warning:
    every other unsafe setting degrades security, while a published signing key
    hands out admin tokens to anyone who has read the repository.
    """
    resolved = Settings()
    if resolved.looks_deployed and resolved.jwt_secret == DEV_JWT_SECRET:
        raise InsecureConfiguration(
            "JWT_SECRET is still the development default while pointing at a "
            "deployed database. Anyone can forge a token for any account, "
            "including an admin. Generate one and set it:\n"
            "  openssl rand -hex 32"
        )
    return resolved


settings = get_settings()
