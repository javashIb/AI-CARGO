"""Phone-OTP identity (CLAUDE.md §7).

No SMS provider is integrated — that is on the §1 cut list. The OTP *flow* is
real (hashed codes, expiry, attempt limits, rate limiting); only delivery is
stubbed. In DEMO_MODE the code is always `000000` and is returned in the
response so the login can be driven from stage without a phone.
"""

from __future__ import annotations

import logging
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import bcrypt
import jwt
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.cache import get_redis
from app.config import settings
from app.errors import RateLimitError, UnauthorizedError
from app.models.enums import UserRole
from app.models.user import OtpCode, User

logger = logging.getLogger(__name__)

OTP_LENGTH = 6
OTP_TTL_MINUTES = 5
OTP_MAX_ATTEMPTS = 5
DEMO_OTP_CODE = "000000"

#: Three requests per phone per ten minutes.
RATE_LIMIT_MAX = 3
RATE_LIMIT_WINDOW_SECONDS = 600

TokenType = Literal["access", "refresh"]


# --------------------------------------------------------------------------- #
# phone normalisation
# --------------------------------------------------------------------------- #


def normalize_phone(raw: str) -> str:
    """Coerce user input to E.164 for Uzbekistan (+998XXXXXXXXX).

    Accepts the forms people actually type: `901234567`, `+998 90 123 45 67`,
    `998901234567`, `8 90 123 45 67`.
    """
    digits = "".join(character for character in raw if character.isdigit())

    if digits.startswith("998") and len(digits) == 12:
        pass
    elif len(digits) == 9:
        digits = f"998{digits}"
    elif len(digits) == 10 and digits.startswith("8"):
        digits = f"998{digits[1:]}"
    else:
        raise UnauthorizedError(
            "Telefon raqami noto'g'ri formatda", code="INVALID_PHONE", field="phone"
        )

    return f"+{digits}"


# --------------------------------------------------------------------------- #
# OTP lifecycle
# --------------------------------------------------------------------------- #


def hash_code(code: str) -> str:
    """bcrypt hash — the plaintext code is never persisted."""
    return bcrypt.hashpw(code.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def verify_code(code: str, code_hash: str) -> bool:
    try:
        return bcrypt.checkpw(code.encode("utf-8"), code_hash.encode("utf-8"))
    except ValueError:
        return False


def generate_code() -> str:
    """A cryptographically random 6-digit code, or the fixed demo code."""
    if settings.demo_mode:
        return DEMO_OTP_CODE
    return f"{secrets.randbelow(10 ** OTP_LENGTH):0{OTP_LENGTH}d}"


async def enforce_rate_limit(phone: str) -> None:
    """Three OTP requests per phone per ten minutes, counted in Redis.

    Fails open: if Redis is down the login still works, because a broken cache
    must never be able to lock a judge out mid-demo.
    """
    key = f"otp:rate:{phone}"
    try:
        client = get_redis()
        count = await client.incr(key)
        if count == 1:
            await client.expire(key, RATE_LIMIT_WINDOW_SECONDS)
        if count > RATE_LIMIT_MAX:
            ttl = await client.ttl(key)
            raise RateLimitError(
                f"Juda ko'p urinish. {max(ttl, 1)} soniyadan keyin qayta urining.",
                code="OTP_RATE_LIMITED",
            )
    except RateLimitError:
        raise
    except Exception:
        logger.warning("redis unavailable; skipping OTP rate limit", exc_info=True)


async def request_otp(session: AsyncSession, raw_phone: str) -> dict[str, Any]:
    """Issue a one-time code for a phone number."""
    phone = normalize_phone(raw_phone)
    await enforce_rate_limit(phone)

    code = generate_code()
    expires_at = datetime.now(UTC) + timedelta(minutes=OTP_TTL_MINUTES)

    # Retire any live codes so only the newest can be redeemed.
    await session.execute(
        update(OtpCode)
        .where(OtpCode.phone == phone, OtpCode.consumed.is_(False))
        .values(consumed=True)
    )
    session.add(OtpCode(phone=phone, code_hash=hash_code(code), expires_at=expires_at))
    await session.commit()

    if settings.demo_mode:
        # Returned in the body only in demo mode; never in production.
        return {
            "phone": phone,
            "expires_in": OTP_TTL_MINUTES * 60,
            "demo_mode": True,
            "code": code,
        }

    logger.info("OTP issued for %s (delivery not integrated)", phone)
    return {"phone": phone, "expires_in": OTP_TTL_MINUTES * 60, "demo_mode": False}


async def verify_otp(
    session: AsyncSession, raw_phone: str, code: str
) -> tuple[User, bool]:
    """Redeem a code, creating the account on first successful login.

    Returns the user and whether this call created them.
    """
    phone = normalize_phone(raw_phone)

    record = (
        await session.execute(
            select(OtpCode)
            .where(
                OtpCode.phone == phone,
                OtpCode.consumed.is_(False),
                OtpCode.expires_at > datetime.now(UTC),
            )
            .order_by(OtpCode.expires_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    if record is None:
        raise UnauthorizedError(
            "Kod muddati tugagan yoki topilmadi", code="OTP_NOT_FOUND", field="code"
        )

    if record.attempts >= OTP_MAX_ATTEMPTS:
        record.consumed = True
        await session.commit()
        raise UnauthorizedError(
            "Juda ko'p noto'g'ri urinish. Yangi kod so'rang.",
            code="OTP_ATTEMPTS_EXCEEDED",
            field="code",
        )

    if not verify_code(code, record.code_hash):
        record.attempts += 1
        await session.commit()
        raise UnauthorizedError("Kod noto'g'ri", code="OTP_INVALID", field="code")

    record.consumed = True

    user = (
        await session.execute(select(User).where(User.phone == phone))
    ).scalar_one_or_none()

    created = False
    if user is None:
        user = User(
            phone=phone,
            full_name="Yangi foydalanuvchi",
            roles=[UserRole.SHIPPER],
            locale="uz",
        )
        session.add(user)
        created = True
    elif not user.is_active:
        raise UnauthorizedError("Hisob faol emas", code="ACCOUNT_INACTIVE")

    await session.commit()
    await session.refresh(user)
    return user, created


# --------------------------------------------------------------------------- #
# JWT
# --------------------------------------------------------------------------- #


def _encode(subject: uuid.UUID, token_type: TokenType, ttl: timedelta) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(subject),
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + ttl).timestamp()),
        "jti": secrets.token_urlsafe(12),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(user_id: uuid.UUID) -> str:
    """Short-lived token, 15 minutes (CLAUDE.md §2)."""
    return _encode(user_id, "access", timedelta(minutes=settings.access_token_ttl_minutes))


def create_refresh_token(user_id: uuid.UUID) -> str:
    """Long-lived token, 30 days. Rotated on every refresh."""
    return _encode(user_id, "refresh", timedelta(days=settings.refresh_token_ttl_days))


def decode_token(token: str, expected_type: TokenType) -> uuid.UUID:
    """Validate a token and return its subject, or raise UNAUTHORIZED."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret, algorithms=[settings.jwt_algorithm]
        )
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Token muddati tugagan", code="TOKEN_EXPIRED") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Token yaroqsiz", code="TOKEN_INVALID") from exc

    if payload.get("type") != expected_type:
        raise UnauthorizedError(
            f"Expected a {expected_type} token", code="TOKEN_WRONG_TYPE"
        )

    try:
        return uuid.UUID(str(payload["sub"]))
    except (KeyError, ValueError) as exc:
        raise UnauthorizedError("Token subject yaroqsiz", code="TOKEN_INVALID") from exc


def issue_tokens(user: User) -> dict[str, Any]:
    return {
        "access_token": create_access_token(user.id),
        "refresh_token": create_refresh_token(user.id),
        "token_type": "bearer",
        "expires_in": settings.access_token_ttl_minutes * 60,
    }


async def rotate_refresh_token(
    session: AsyncSession, refresh_token: str
) -> tuple[User, dict[str, Any]]:
    """Exchange a refresh token for a fresh pair."""
    user_id = decode_token(refresh_token, "refresh")
    user = (
        await session.execute(select(User).where(User.id == user_id))
    ).scalar_one_or_none()

    if user is None or not user.is_active:
        raise UnauthorizedError("Foydalanuvchi topilmadi", code="USER_NOT_FOUND")

    return user, issue_tokens(user)


async def demo_login(session: AsyncSession, phone: str) -> tuple[User, dict[str, Any]]:
    """One-click login for the seeded personas — the landing page's Enter Demo.

    Only reachable when DEMO_MODE is on, and only for accounts that already
    exist in the seed.
    """
    if not settings.demo_mode:
        raise UnauthorizedError("Demo rejimi o'chirilgan", code="DEMO_MODE_DISABLED")

    normalized = normalize_phone(phone)
    user = (
        await session.execute(select(User).where(User.phone == normalized))
    ).scalar_one_or_none()
    if user is None:
        raise UnauthorizedError(
            f"Demo hisob topilmadi: {normalized}", code="DEMO_USER_NOT_FOUND"
        )

    return user, issue_tokens(user)


def serialize_user(user: User) -> dict[str, Any]:
    return {
        "id": str(user.id),
        "phone": user.phone,
        "full_name": user.full_name,
        "company_name": user.company_name,
        "roles": [role.value if hasattr(role, "value") else str(role) for role in user.roles],
        "locale": user.locale,
        "rating": float(user.rating),
        "rating_count": user.rating_count,
        "completed_trips": user.completed_trips,
        "is_verified": user.is_verified,
    }


async def user_home_point(session: AsyncSession, user_id: uuid.UUID) -> dict[str, float] | None:
    """The user's home coordinates, for centring their first map view."""
    row = (
        await session.execute(
            text(
                "SELECT ST_Y(home_location::geometry) AS lat, "
                "ST_X(home_location::geometry) AS lng "
                "FROM users WHERE id = :id AND home_location IS NOT NULL"
            ),
            {"id": user_id},
        )
    ).mappings().first()
    return {"lat": float(row["lat"]), "lng": float(row["lng"])} if row else None
