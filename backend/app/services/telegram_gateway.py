"""Telegram Gateway API — the official Verification Codes service.

This is `gatewayapi.telegram.org`, not the Bot API, and the distinction is the
whole point. A BotFather bot cannot message a phone number it has never spoken
to: the recipient must first open the bot and share their contact, which is a
step a driver installing a freight app will not complete. The Gateway delivers
straight to any Telegram account from a phone number in E.164.

**We generate the code, Telegram delivers it.** The Gateway will happily invent
a code itself (`code_length`) and verify it for us via `checkVerificationStatus`.
We do not use that mode, because it would move expiry, attempt limiting and
one-time use onto Telegram's side and out of ours — and those rules already
exist here, tested, in `services/auth.py`. Supplying our own `code` keeps the
bcrypt hash, the five-attempt ceiling and the single-use guarantee exactly where
they are, and reduces Telegram's role to transport. The request_id is still
stored, so a superseded code can be revoked and a "I never got it" support
question has something to look up.

The access token is server-side only. It authorises sending messages billed to
this account, so it must never be handed to the mobile client.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx

from app.config import settings
from app.errors import AppError

logger = logging.getLogger(__name__)

BASE_URL = "https://gatewayapi.telegram.org"

#: Gateway error codes mapped to something a driver can act on. Anything not
#: listed falls through to a generic message — the raw code is logged, never
#: shown, because "SENDER_NOT_OWNED" tells the user nothing and tells an
#: attacker something.
_USER_FACING: dict[str, str] = {
    "PHONE_NUMBER_INVALID": "Telefon raqami noto'g'ri",
    "PHONE_NUMBER_NOT_FOUND": (
        "Bu raqamda Telegram akkaunti topilmadi. "
        "Telegram o'rnatilgan raqamdan foydalaning."
    ),
    "PHONE_NUMBER_NOT_REACHABLE": (
        "Bu raqamga Telegram orqali kod yuborib bo'lmadi. "
        "Telegram o'rnatilgan raqamdan foydalaning."
    ),
    "CODE_INVALID": "Kod noto'g'ri",
    "REQUEST_ID_INVALID": "Sessiya eskirgan. Kodni qayta so'rang.",
}

#: Errors that mean *this number cannot be reached*, as opposed to *we are
#: misconfigured*. The distinction decides whether the user should try another
#: number or whether an operator needs to fix something.
UNREACHABLE = frozenset(
    {
        "PHONE_NUMBER_INVALID",
        "PHONE_NUMBER_NOT_FOUND",
        "PHONE_NUMBER_NOT_REACHABLE",
    }
)


class GatewayError(AppError):
    """A Gateway call that did not succeed.

    `reason` is Telegram's raw code, for logs and for callers that need to
    branch. `message` is what the user sees.
    """

    status_code = 502
    code = "TELEGRAM_GATEWAY_ERROR"

    def __init__(self, reason: str, *, message: str | None = None) -> None:
        self.reason = reason
        super().__init__(
            message
            or _USER_FACING.get(
                reason, "Tasdiqlash kodini yuborib bo'lmadi. Qayta urinib ko'ring."
            ),
            code="TELEGRAM_UNREACHABLE" if reason in UNREACHABLE else None,
            status_code=422 if reason in UNREACHABLE else 502,
        )


@dataclass(frozen=True)
class SendResult:
    """What came back from a successful `sendVerificationMessage`."""

    request_id: str
    delivery_status: str | None
    remaining_balance: float | None


def is_configured() -> bool:
    """Whether a Gateway token is present.

    Without one the platform falls back to the behaviour CLAUDE.md §1 specified:
    the OTP flow is real, delivery is not wired up.
    """
    return bool(settings.telegram_gateway_token)


class TelegramGateway:
    """Thin client over the four Gateway methods this product uses."""

    def __init__(
        self,
        token: str | None = None,
        *,
        timeout: float = 12.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.token = token or settings.telegram_gateway_token
        self.timeout = timeout
        #: Test seam. Production leaves this unset and httpx dials the network;
        #: the alternative is patching module internals from the tests, which
        #: then pass whether or not the request was built correctly.
        self.transport = transport

    async def _call(self, method: str, payload: dict[str, Any]) -> dict[str, Any]:
        """POST one method and unwrap the envelope.

        Every Gateway response is `{"ok": bool, ...}`; failures carry an `error`
        string rather than an HTTP status, so a 200 is not success on its own.
        """
        if not self.token:
            raise GatewayError("ACCESS_TOKEN_REQUIRED")

        body = {k: v for k, v in payload.items() if v is not None}

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout, transport=self.transport
            ) as client:
                response = await client.post(
                    f"{BASE_URL}/{method}",
                    json=body,
                    headers={"Authorization": f"Bearer {self.token}"},
                )
        except httpx.HTTPError as exc:
            # A timeout is not a rejected phone number. Saying so keeps the user
            # from concluding their perfectly good number is unsupported.
            logger.warning("telegram gateway %s unreachable: %s", method, exc)
            raise GatewayError("NETWORK_ERROR") from exc

        try:
            data = response.json()
        except ValueError as exc:
            logger.error(
                "telegram gateway %s returned non-JSON (%s)", method, response.status_code
            )
            raise GatewayError("BAD_RESPONSE") from exc

        if not data.get("ok"):
            reason = str(data.get("error") or f"HTTP_{response.status_code}")
            # The payload is not logged: it contains the verification code.
            logger.warning("telegram gateway %s failed: %s", method, reason)
            raise GatewayError(reason)

        result = data.get("result")
        return result if isinstance(result, dict) else {}

    async def check_send_ability(self, phone_e164: str) -> str:
        """Ask whether this number can receive a verification message.

        Called before an OTP row is written, so an unreachable number produces a
        clear error instead of a code that silently goes nowhere and a user
        staring at an input box. The returned request_id is passed to the send,
        which is also what stops the ability check being billed twice.
        """
        result = await self._call("checkSendAbility", {"phone_number": phone_e164})
        request_id = result.get("request_id")
        if not request_id:
            raise GatewayError("REQUEST_ID_MISSING")
        return str(request_id)

    async def send_verification_message(
        self,
        phone_e164: str,
        *,
        code: str,
        request_id: str | None = None,
        ttl_seconds: int | None = None,
    ) -> SendResult:
        """Deliver `code` to `phone_e164` through Telegram's verification service."""
        result = await self._call(
            "sendVerificationMessage",
            {
                "phone_number": phone_e164,
                "request_id": request_id,
                "code": code,
                "sender_username": settings.telegram_sender_username or None,
                "ttl": ttl_seconds or settings.telegram_code_ttl_seconds,
            },
        )
        delivery = result.get("delivery_status") or {}
        return SendResult(
            request_id=str(result.get("request_id") or request_id or ""),
            delivery_status=delivery.get("status"),
            remaining_balance=result.get("remaining_balance"),
        )

    async def check_verification_status(
        self, request_id: str, *, code: str | None = None
    ) -> dict[str, Any]:
        """Delivery and verification state for one request.

        Used for diagnostics — "was it delivered?" — not on the login path,
        because the code is verified locally against its bcrypt hash.
        """
        return await self._call(
            "checkVerificationStatus",
            {"request_id": request_id, "code": code},
        )

    async def revoke(self, request_id: str) -> None:
        """Withdraw a verification message that no longer means anything.

        Best effort. Requesting a new code supersedes the old one in our
        database whether or not Telegram cooperates, so a failure here is logged
        and swallowed rather than allowed to fail the user's login.
        """
        try:
            await self._call("revokeVerificationMessage", {"request_id": request_id})
        except GatewayError as exc:
            logger.info("could not revoke telegram request %s: %s", request_id, exc.reason)


def get_gateway() -> TelegramGateway:
    """The configured client."""
    return TelegramGateway()
