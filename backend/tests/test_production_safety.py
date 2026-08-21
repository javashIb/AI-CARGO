"""The settings that decide whether a deployment is safe to expose.

Every one of these has a development value that is convenient locally and a
live vulnerability in front of real users. The defaults used to be the
convenient ones, so a deployment that simply never set a variable got the
unsafe answer — these tests pin the opposite.
"""

from __future__ import annotations

import pytest

from app.config import DEV_JWT_SECRET, InsecureConfiguration, Settings

LOCAL = "postgresql+asyncpg://u:p@localhost:5432/d"
MANAGED = "postgresql+asyncpg://u:p@ep-cool-name.eu-central-1.aws.neon.tech:5432/d"


def _settings(**overrides: object) -> Settings:
    base: dict[str, object] = {"database_url": LOCAL, "jwt_secret": "not-the-default"}
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


class TestDefaults:
    def test_an_unset_environment_is_the_safe_one(self) -> None:
        # Nothing configured at all must not mean "OTP is 000000, tracebacks
        # are public, and the refresh cookie travels over plain HTTP".
        settings = _settings()
        assert settings.demo_mode is False
        assert settings.debug is False

    def test_a_managed_database_counts_as_deployed(self) -> None:
        assert _settings(database_url=MANAGED).looks_deployed is True
        assert _settings(database_url=LOCAL).looks_deployed is False

    @pytest.mark.parametrize(
        "host",
        ["localhost", "127.0.0.1", "postgres", "db"],
        ids=["localhost", "loopback", "compose service", "compose alias"],
    )
    def test_local_hosts_are_not_deployments(self, host: str) -> None:
        settings = _settings(database_url=f"postgresql+asyncpg://u:p@{host}:5432/d")
        assert settings.looks_deployed is False


class TestFailClosed:
    def test_the_development_signing_key_is_refused_on_a_deployment(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The one check that stops the process rather than warning: this key is
        # in the repository, so anyone reading it can forge a token for any
        # account, admin included.
        from app.config import get_settings

        monkeypatch.setenv("DATABASE_URL", MANAGED)
        monkeypatch.setenv("JWT_SECRET", DEV_JWT_SECRET)
        get_settings.cache_clear()
        try:
            with pytest.raises(InsecureConfiguration, match="JWT_SECRET"):
                get_settings()
        finally:
            get_settings.cache_clear()

    def test_a_real_key_on_a_deployment_is_accepted(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from app.config import get_settings

        monkeypatch.setenv("DATABASE_URL", MANAGED)
        monkeypatch.setenv("JWT_SECRET", "a-real-secret")
        get_settings.cache_clear()
        try:
            assert get_settings().jwt_secret == "a-real-secret"
        finally:
            get_settings.cache_clear()

    def test_the_development_key_is_fine_on_a_laptop(self) -> None:
        settings = Settings(database_url=LOCAL, jwt_secret=DEV_JWT_SECRET)
        assert not settings.looks_deployed


class TestSafetyWarnings:
    def test_a_laptop_is_never_warned_about(self) -> None:
        # Otherwise the warning becomes noise and stops being read.
        assert _settings(demo_mode=True, debug=True).safety_warnings() == []

    def test_demo_mode_on_a_deployment_is_reported(self) -> None:
        warnings = _settings(database_url=MANAGED, demo_mode=True).safety_warnings()
        assert any("DEMO_MODE" in w for w in warnings)

    def test_debug_on_a_deployment_is_reported(self) -> None:
        warnings = _settings(database_url=MANAGED, debug=True).safety_warnings()
        assert any("DEBUG" in w for w in warnings)

    def test_a_wildcard_origin_is_reported(self) -> None:
        warnings = _settings(
            database_url=MANAGED, cors_origins="*"
        ).safety_warnings()
        assert any("'*'" in w for w in warnings)

    def test_localhost_only_cors_is_reported(self) -> None:
        warnings = _settings(
            database_url=MANAGED, cors_origins="http://localhost:3000"
        ).safety_warnings()
        assert any("localhost" in w for w in warnings)

    def test_undeliverable_otp_is_reported(self) -> None:
        # Codes are generated and nothing carries them, so nobody can sign in.
        warnings = _settings(
            database_url=MANAGED,
            demo_mode=False,
            telegram_gateway_token="",
            cors_origins="https://ai-cargo.uz",
        ).safety_warnings()
        assert any("TELEGRAM_GATEWAY_TOKEN" in w for w in warnings)

    def test_a_fully_configured_deployment_is_silent(self) -> None:
        warnings = _settings(
            database_url=MANAGED,
            demo_mode=False,
            debug=False,
            cors_origins="https://ai-cargo.uz",
            telegram_gateway_token="tg-token",
        ).safety_warnings()
        assert warnings == []


class TestServerlessDefaults:
    """The shape a Vercel deployment actually has.

    Reported from production as `demo_mode: true` with no DEMO_MODE variable
    set anywhere — which would mean the OTP was fixed at 000000 and
    /demo/reset could truncate the database unauthenticated. These pin the
    opposite so it cannot come back, and so the answer to "is the default
    safe?" is a test rather than an argument.

    `_env_file=None` throughout: the result must not depend on whether the
    machine running the tests happens to have a .env lying around.
    """

    def test_vercel_with_no_demo_mode_variable_is_not_in_demo_mode(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("VERCEL", "1")
        monkeypatch.delenv("DEMO_MODE", raising=False)
        monkeypatch.delenv("DEBUG", raising=False)

        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=MANAGED,
            jwt_secret="not-the-default",
        )

        assert settings.serverless is True
        assert settings.demo_mode is False
        assert settings.debug is False

    def test_lambda_is_treated_the_same_way(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.delenv("VERCEL", raising=False)
        monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "ai-cargo-api")
        monkeypatch.delenv("DEMO_MODE", raising=False)

        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=MANAGED,
            jwt_secret="not-the-default",
        )

        assert settings.serverless is True
        assert settings.demo_mode is False

    def test_the_audit_is_quiet_about_demo_mode_when_it_is_unset(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # If the default were true, this deployment would be reported as
        # insecure without anyone having configured anything.
        monkeypatch.setenv("VERCEL", "1")
        monkeypatch.delenv("DEMO_MODE", raising=False)

        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=MANAGED,
            jwt_secret="not-the-default",
            cors_origins="https://ai-cargo.uz",
            telegram_gateway_token="tg-token",
            blob_read_write_token="blob-token",
        )

        assert settings.safety_warnings() == []

    def test_demo_mode_is_still_available_when_asked_for(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # The stage demo is a real product mode: switching it on deliberately
        # must keep working, and must be reported as unsafe when deployed.
        monkeypatch.setenv("VERCEL", "1")
        monkeypatch.setenv("DEMO_MODE", "true")

        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=MANAGED,
            jwt_secret="not-the-default",
        )

        assert settings.demo_mode is True
        assert any("DEMO_MODE" in w for w in settings.safety_warnings())

    @pytest.mark.parametrize("value", ["true", "True", "1", "yes", "on"])
    def test_the_usual_ways_of_writing_true_all_work(
        self, monkeypatch: pytest.MonkeyPatch, value: str
    ) -> None:
        # Local development sets DEMO_MODE in docker-compose; a form of "true"
        # that silently parsed as false would break the demo, not secure it.
        monkeypatch.setenv("DEMO_MODE", value)
        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=LOCAL,
            jwt_secret="not-the-default",
        )
        assert settings.demo_mode is True

    def test_local_development_is_unaffected(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        # docker-compose.yml passes DEMO_MODE=true explicitly, so the compose
        # workflow keeps its fixed 000000 code.
        monkeypatch.delenv("VERCEL", raising=False)
        monkeypatch.setenv("DEMO_MODE", "true")

        settings = Settings(
            _env_file=None,  # type: ignore[call-arg]
            database_url=LOCAL,
            jwt_secret=DEV_JWT_SECRET,
        )

        assert settings.serverless is False
        assert settings.demo_mode is True
        # A laptop is never nagged about it.
        assert settings.safety_warnings() == []
