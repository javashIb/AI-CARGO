"""Telegram Gateway client, against a stubbed transport.

No network. Every test drives a fake transport that records what was sent and
replies with a real Gateway envelope, so a request built wrongly fails here
rather than in front of a driver who never gets a code.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx
import pytest

from app.services.telegram_gateway import (
    BASE_URL,
    GatewayError,
    TelegramGateway,
    is_configured,
)

TOKEN = "test-gateway-token"
PHONE = "+998901234567"
CODE = "483920"


class Recorder:
    """A transport that answers with canned envelopes and remembers the calls."""

    def __init__(self, *responses: tuple[int, dict[str, Any]]) -> None:
        self.responses = list(responses)
        self.requests: list[httpx.Request] = []

    def transport(self) -> httpx.MockTransport:
        def handler(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            status, body = (
                self.responses.pop(0) if self.responses else (200, {"ok": True})
            )
            return httpx.Response(status, json=body)

        return httpx.MockTransport(handler)

    def client(self) -> TelegramGateway:
        return TelegramGateway(TOKEN, transport=self.transport())

    @property
    def last_body(self) -> dict[str, Any]:
        import json

        return json.loads(self.requests[-1].content)


def ok(result: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    return 200, {"ok": True, "result": result}


def err(reason: str, status: int = 400) -> tuple[int, dict[str, Any]]:
    return status, {"ok": False, "error": reason}


class TestConfiguration:
    def test_reports_unconfigured_without_a_token(self, monkeypatch) -> None:
        from app.config import settings

        monkeypatch.setattr(settings, "telegram_gateway_token", "", raising=False)
        assert is_configured() is False

    def test_reports_configured_with_a_token(self, monkeypatch) -> None:
        from app.config import settings

        monkeypatch.setattr(settings, "telegram_gateway_token", "x", raising=False)
        assert is_configured() is True

    async def test_calling_without_a_token_fails_before_any_request(self) -> None:
        recorder = Recorder()
        gateway = TelegramGateway("", transport=recorder.transport())

        with pytest.raises(GatewayError) as caught:
            await gateway.check_send_ability(PHONE)

        assert caught.value.reason == "ACCESS_TOKEN_REQUIRED"
        assert recorder.requests == []


class TestCheckSendAbility:
    async def test_returns_the_request_id(self) -> None:
        recorder = Recorder(ok({"request_id": "req-1"}))

        request_id = await recorder.client().check_send_ability(PHONE)

        assert request_id == "req-1"
        assert recorder.requests[-1].url == httpx.URL(f"{BASE_URL}/checkSendAbility")
        assert recorder.last_body == {"phone_number": PHONE}

    async def test_sends_the_token_as_a_bearer_header(self) -> None:
        recorder = Recorder(ok({"request_id": "req-1"}))

        await recorder.client().check_send_ability(PHONE)

        assert recorder.requests[-1].headers["authorization"] == f"Bearer {TOKEN}"

    @pytest.mark.parametrize(
        "reason",
        ["PHONE_NUMBER_INVALID", "PHONE_NUMBER_NOT_FOUND", "PHONE_NUMBER_NOT_REACHABLE"],
    )
    async def test_an_unreachable_number_is_the_users_problem_not_a_server_fault(
        self, reason: str
    ) -> None:
        """422 with a message that tells the driver what to do about it.

        A 502 here would be wrong twice over: it blames the server, and it makes
        the client retry something that will never succeed.
        """
        recorder = Recorder(err(reason))

        with pytest.raises(GatewayError) as caught:
            await recorder.client().check_send_ability(PHONE)

        assert caught.value.status_code == 422
        assert caught.value.code == "TELEGRAM_UNREACHABLE"
        assert caught.value.reason == reason
        assert caught.value.message and reason not in caught.value.message

    @pytest.mark.parametrize(
        "reason", ["PHONE_NUMBER_NOT_FOUND", "PHONE_NUMBER_NOT_REACHABLE"]
    )
    async def test_a_number_with_no_telegram_account_says_so(self, reason: str) -> None:
        """The fix differs from a malformed number: install Telegram, or use
        the number that has it. A generic "invalid phone" would send the driver
        to re-check digits that were fine."""
        recorder = Recorder(err(reason))

        with pytest.raises(GatewayError) as caught:
            await recorder.client().check_send_ability(PHONE)

        assert "Telegram" in caught.value.message

    async def test_a_configuration_fault_stays_a_server_error(self) -> None:
        recorder = Recorder(err("SENDER_NOT_OWNED"))

        with pytest.raises(GatewayError) as caught:
            await recorder.client().check_send_ability(PHONE)

        assert caught.value.status_code == 502
        # The raw reason is for us; the user gets something actionable instead.
        assert "SENDER_NOT_OWNED" not in caught.value.message

    async def test_a_network_failure_is_not_reported_as_a_bad_number(self) -> None:
        """A timeout must not convince a user their good number is unsupported."""

        def boom(request: httpx.Request) -> httpx.Response:
            raise httpx.ConnectTimeout("timed out", request=request)

        gateway = TelegramGateway(TOKEN, transport=httpx.MockTransport(boom))

        with pytest.raises(GatewayError) as caught:
            await gateway.check_send_ability(PHONE)

        assert caught.value.reason == "NETWORK_ERROR"
        assert caught.value.status_code == 502

    async def test_a_success_envelope_without_a_request_id_is_rejected(self) -> None:
        recorder = Recorder(ok({}))

        with pytest.raises(GatewayError) as caught:
            await recorder.client().check_send_ability(PHONE)

        assert caught.value.reason == "REQUEST_ID_MISSING"

    async def test_non_json_response_does_not_crash_the_login(self) -> None:
        def html(request: httpx.Request) -> httpx.Response:
            return httpx.Response(502, text="<html>bad gateway</html>")

        gateway = TelegramGateway(TOKEN, transport=httpx.MockTransport(html))

        with pytest.raises(GatewayError) as caught:
            await gateway.check_send_ability(PHONE)

        assert caught.value.reason == "BAD_RESPONSE"


class TestSendVerificationMessage:
    async def test_sends_our_own_code_and_the_reused_request_id(self) -> None:
        """We generate the code; Telegram is transport.

        Passing `code` rather than `code_length` is what keeps expiry, attempt
        limits and one-time use on our side, where they are already tested.
        """
        recorder = Recorder(
            ok(
                {
                    "request_id": "req-1",
                    "delivery_status": {"status": "sent"},
                    "remaining_balance": 41.5,
                }
            )
        )

        result = await recorder.client().send_verification_message(
            PHONE, code=CODE, request_id="req-1", ttl_seconds=300
        )

        body = recorder.last_body
        assert body["phone_number"] == PHONE
        assert body["code"] == CODE
        assert body["request_id"] == "req-1"
        assert body["ttl"] == 300
        # Telegram-generated codes are deliberately not used.
        assert "code_length" not in body

        assert result.request_id == "req-1"
        assert result.delivery_status == "sent"
        assert result.remaining_balance == 41.5

    async def test_omits_keys_that_have_no_value(self) -> None:
        """Sending `"sender_username": null` is rejected by the Gateway."""
        recorder = Recorder(ok({"request_id": "req-2"}))

        await recorder.client().send_verification_message(PHONE, code=CODE)

        assert "sender_username" not in recorder.last_body
        assert "request_id" not in recorder.last_body

    async def test_the_verification_code_is_never_written_to_the_log(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        """A code in a log file is a credential in a log file.

        The failing path is the dangerous one: it is where a naive
        implementation dumps the request payload to help with debugging.
        """
        recorder = Recorder(err("BALANCE_NOT_ENOUGH"))

        with caplog.at_level(logging.DEBUG), pytest.raises(GatewayError):
            await recorder.client().send_verification_message(PHONE, code=CODE)

        assert CODE not in caplog.text
        assert "BALANCE_NOT_ENOUGH" in caplog.text


class TestRevoke:
    async def test_revokes_by_request_id(self) -> None:
        recorder = Recorder(ok({}))

        await recorder.client().revoke("req-9")

        assert recorder.requests[-1].url.path.endswith("/revokeVerificationMessage")
        assert recorder.last_body == {"request_id": "req-9"}

    async def test_a_failed_revoke_does_not_raise(self) -> None:
        """Cleanup must never fail the request that triggered it.

        The old code is already retired in our database, so a Telegram message
        that outlives it is untidy, not unsafe.
        """
        recorder = Recorder(err("REQUEST_ID_INVALID"))

        await recorder.client().revoke("req-gone")


class TestCheckVerificationStatus:
    async def test_passes_the_request_id_and_code(self) -> None:
        recorder = Recorder(
            ok({"verification_status": {"status": "code_valid"}})
        )

        status = await recorder.client().check_verification_status("req-1", code=CODE)

        assert recorder.last_body == {"request_id": "req-1", "code": CODE}
        assert status["verification_status"]["status"] == "code_valid"


class TestRequestOtpWiring:
    """`request_otp` against the Gateway, with the transport stubbed.

    Covers the ordering decision: reachability is checked *before* an OTP row
    exists, so a number with no Telegram account never leaves a valid code
    sitting in the database with no way for anyone to receive it.
    """

    pytestmark = pytest.mark.db

    @staticmethod
    def _phone() -> str:
        """A phone nobody has used this run.

        The OTP rate limiter counts in Redis, which outlives the test process.
        A fixed number makes the fourth run of these tests fail on a limit that
        has nothing to do with what is being tested.
        """
        import random

        return f"+99890{random.randint(1000000, 9999999):07d}"[:13]

    @staticmethod
    def _configure(monkeypatch, recorder: Recorder) -> None:
        from app.config import settings
        from app.services import auth as auth_service

        monkeypatch.setattr(settings, "telegram_gateway_token", TOKEN, raising=False)
        monkeypatch.setattr(settings, "demo_mode", False, raising=False)
        monkeypatch.setattr(
            auth_service,
            "get_gateway",
            lambda: TelegramGateway(TOKEN, transport=recorder.transport()),
        )

    async def test_a_delivered_code_records_the_request_id(
        self, db_session, monkeypatch
    ) -> None:
        from sqlalchemy import text as sql

        from app.services.auth import request_otp

        recorder = Recorder(
            ok({"request_id": "req-live"}),
            ok({"request_id": "req-live", "delivery_status": {"status": "sent"}}),
        )
        self._configure(monkeypatch, recorder)

        phone = self._phone()
        result = await request_otp(db_session, phone)

        assert result["channel"] == "TELEGRAM"
        assert result["delivery_status"] == "sent"
        assert "code" not in result

        row = (
            await db_session.execute(
                sql(
                    "SELECT telegram_request_id, channel::text, consumed FROM otp_codes"
                    " WHERE phone = :p ORDER BY expires_at DESC LIMIT 1"
                ),
                {"p": phone},
            )
        ).one()
        assert row[0] == "req-live"
        assert row[1] == "TELEGRAM"
        assert row[2] is False

    async def test_an_unreachable_number_creates_no_otp_row(
        self, db_session, monkeypatch
    ) -> None:
        from sqlalchemy import text as sql

        from app.services.auth import request_otp

        recorder = Recorder(err("PHONE_NUMBER_NOT_FOUND"))
        self._configure(monkeypatch, recorder)
        phone = self._phone()

        with pytest.raises(GatewayError) as caught:
            await request_otp(db_session, phone)

        assert caught.value.code == "TELEGRAM_UNREACHABLE"
        count = (
            await db_session.execute(
                sql("SELECT count(*) FROM otp_codes WHERE phone = :p"),
                {"p": phone},
            )
        ).scalar_one()
        assert count == 0

    async def test_a_failed_send_retires_the_code_it_could_not_deliver(
        self, db_session, monkeypatch
    ) -> None:
        """Nobody received it, so leaving it redeemable only widens the window."""
        from sqlalchemy import text as sql

        from app.services.auth import request_otp

        recorder = Recorder(ok({"request_id": "req-x"}), err("BALANCE_NOT_ENOUGH"))
        self._configure(monkeypatch, recorder)
        phone = self._phone()

        with pytest.raises(GatewayError):
            await request_otp(db_session, phone)

        row = (
            await db_session.execute(
                sql(
                    "SELECT consumed, delivery_error FROM otp_codes"
                    " WHERE phone = :p ORDER BY expires_at DESC LIMIT 1"
                ),
                {"p": phone},
            )
        ).one()
        assert row[0] is True
        assert row[1] == "BALANCE_NOT_ENOUGH"
