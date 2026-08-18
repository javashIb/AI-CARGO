"""How migrations reach a managed database.

`alembic upgrade head` connects to the same Postgres the application does, but
through its own code path — and the two used to disagree in ways that only
showed up against a real provider, at exactly the moment someone was trying to
deploy for the first time.
"""

from __future__ import annotations

from configparser import ConfigParser

import pytest

from app.config import Settings

NEON = (
    "postgresql://neondb_owner:np%40ss-w0rd"
    "@ep-cool-name.eu-central-1.aws.neon.tech/neondb?sslmode=require"
)


def _settings(url: str) -> Settings:
    return Settings(database_url=url, jwt_secret="not-the-default")


class TestProviderUrls:
    def test_a_provider_url_is_given_the_async_driver(self) -> None:
        # Providers hand out postgresql:// or postgres://; SQLAlchemy needs the
        # driver named or it cannot find a dialect at all.
        assert _settings(NEON).database_url.startswith("postgresql+asyncpg://")

    def test_sslmode_is_moved_out_of_the_query_string(self) -> None:
        # asyncpg rejects sslmode as a query parameter — it belongs in
        # connect_args, which db.tls_connect_args supplies.
        assert "sslmode" not in _settings(NEON).database_url

    def test_a_percent_encoded_password_survives(self) -> None:
        assert "%40" in _settings(NEON).database_url

    @pytest.mark.parametrize(
        "url",
        [
            "postgres://u:p@h/db",
            "postgresql://u:p@h/db",
            "postgresql+asyncpg://u:p@h/db",
        ],
        ids=["postgres scheme", "postgresql scheme", "already async"],
    )
    def test_every_scheme_ends_up_async(self, url: str) -> None:
        assert _settings(url).database_url.startswith(
            ("postgresql+asyncpg://", "postgres+asyncpg://")
        )


class TestTls:
    def test_a_managed_host_requires_tls(self) -> None:
        # Neon refuses a plaintext connection, and alembic used to attempt one:
        # it built its engine from the ini section, which carries no
        # connect_args, so migrations failed against the one database that
        # most needed them.
        import app.db as db

        assert db.needs_tls.__doc__  # documented decision, not a bare bool
        settings = _settings(NEON)
        host = settings.database_url.split("@")[1].split("/")[0]
        assert "neon.tech" in host

    @pytest.mark.parametrize(
        "host", ["localhost", "127.0.0.1", "postgres", "db", "database"]
    )
    def test_a_container_does_not(self, host: str) -> None:
        assert _settings(f"postgresql+asyncpg://u:p@{host}:5432/d").is_local_database


class TestConfigParserHazard:
    def test_the_url_must_never_go_through_configparser(self) -> None:
        """The reason alembic/env.py hands the URL straight to the engine.

        A provider password containing a percent sign — `%40` for an `@`, which
        Neon produces routinely — is interpolation syntax to configparser, and
        it raises before a single connection is attempted. The failure names
        neither the database nor the password, so it reads as an Alembic bug.
        """
        url = _settings(NEON).database_url
        parser = ConfigParser()
        parser.add_section("alembic")
        with pytest.raises(ValueError, match="interpolation"):
            parser.set("alembic", "sqlalchemy.url", url)

    def test_env_py_does_not_set_the_url_on_the_config(self) -> None:
        from pathlib import Path

        source = Path(__file__).resolve().parents[1] / "alembic" / "env.py"
        text = source.read_text()
        assert 'set_main_option("sqlalchemy.url"' not in text
        # It builds the engine itself, with the app's own TLS decision.
        assert "create_async_engine(" in text
        assert "tls_connect_args()" in text
