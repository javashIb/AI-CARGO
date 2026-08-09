"""Auth routes (CLAUDE.md §7).

The refresh token is also set as an httpOnly cookie so the browser can restore
a session without keeping a long-lived credential in JavaScript. The access
token stays in memory on the client.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text

from app.api.deps import CurrentUser, DbSession
from app.config import settings
from app.errors import UnauthorizedError
from app.schemas.auth import (
    DemoLoginIn,
    OtpRequestIn,
    OtpRequestOut,
    OtpVerifyIn,
    RefreshIn,
    TokenPairOut,
    UserOut,
)
from app.schemas.common import GeoPoint
from app.services.auth import (
    demo_login,
    issue_tokens,
    request_otp,
    rotate_refresh_token,
    serialize_user,
    verify_otp,
)
from app.services.fx import all_rates

router = APIRouter()

REFRESH_COOKIE = "yukai_refresh"


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        REFRESH_COOKIE,
        token,
        httponly=True,
        secure=not settings.debug,
        samesite="lax",
        max_age=settings.refresh_token_ttl_days * 24 * 3600,
        path="/",
    )


@router.post(
    "/auth/otp/request",
    response_model=OtpRequestOut,
    tags=["auth"],
    summary="Request a one-time login code",
    description=(
        "Normalises the phone to E.164, stores only a bcrypt hash of the code, "
        "and rate-limits to 3 requests per phone per 10 minutes. In DEMO_MODE "
        "the code is always 000000 and is echoed in the response."
    ),
)
async def otp_request(payload: OtpRequestIn, session: DbSession) -> OtpRequestOut:
    return OtpRequestOut(**await request_otp(session, payload.phone))


@router.post(
    "/auth/otp/verify",
    response_model=TokenPairOut,
    tags=["auth"],
    summary="Redeem a code for an access/refresh token pair",
)
async def otp_verify(
    payload: OtpVerifyIn, session: DbSession, response: Response
) -> TokenPairOut:
    user, _created = await verify_otp(
        session, payload.phone, payload.code, role=payload.role
    )
    tokens = issue_tokens(user)
    _set_refresh_cookie(response, tokens["refresh_token"])
    return TokenPairOut(**tokens, user=UserOut(**serialize_user(user)))


@router.post(
    "/auth/refresh",
    response_model=TokenPairOut,
    tags=["auth"],
    summary="Rotate a refresh token",
)
async def refresh(
    session: DbSession,
    request: Request,
    response: Response,
    payload: RefreshIn | None = None,
) -> TokenPairOut:
    # Prefer an explicit body token (native clients); fall back to the httpOnly
    # cookie, which is how the browser restores a session on page load.
    token = payload.refresh_token if payload and payload.refresh_token else None
    if not token:
        token = request.cookies.get(REFRESH_COOKIE)
    if not token:
        raise UnauthorizedError("Refresh token talab qilinadi", code="NO_REFRESH_TOKEN")

    user, tokens = await rotate_refresh_token(session, token)
    _set_refresh_cookie(response, tokens["refresh_token"])
    return TokenPairOut(**tokens, user=UserOut(**serialize_user(user)))


@router.post(
    "/auth/demo",
    response_model=TokenPairOut,
    tags=["auth"],
    summary="One-click login as a seeded demo persona",
    description=(
        "Powers the landing page's Enter Demo button and the on-stage role "
        "switcher. Available only while DEMO_MODE is enabled."
    ),
)
async def demo(
    payload: DemoLoginIn, session: DbSession, response: Response
) -> TokenPairOut:
    user, tokens = await demo_login(session, payload.phone)
    _set_refresh_cookie(response, tokens["refresh_token"])
    return TokenPairOut(**tokens, user=UserOut(**serialize_user(user)))


@router.post("/auth/logout", tags=["auth"], summary="Clear the refresh cookie")
async def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(REFRESH_COOKIE, path="/")
    return {"ok": True}


@router.get(
    "/me",
    response_model=UserOut,
    tags=["auth"],
    summary="The currently authenticated user",
)
async def me(user: CurrentUser) -> UserOut:
    return UserOut(**serialize_user(user))


class ProfileIn(BaseModel):
    """Fields a user may change about themselves.

    Phone is absent on purpose: it is the identity this account is keyed on, and
    changing it would need its own OTP round trip to prove the new number.
    Roles are absent because a user must not be able to promote themselves.
    """

    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    company_name: str | None = Field(default=None, max_length=160)
    tax_id: str | None = Field(default=None, max_length=32)
    locale: str | None = Field(default=None, min_length=2, max_length=2)
    home_location: GeoPoint | None = None


@router.patch(
    "/me",
    response_model=UserOut,
    tags=["auth"],
    summary="Update the caller's own profile",
)
async def update_me(
    payload: ProfileIn, session: DbSession, user: CurrentUser
) -> UserOut:
    """Partial update — only the fields actually sent are touched."""
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)

    for field in ("full_name", "company_name", "tax_id", "locale"):
        if field in changes:
            setattr(user, field, changes[field])

    if payload.home_location is not None:
        await session.execute(
            text(
                "UPDATE users SET home_location = ST_GeogFromText(:wkt) WHERE id = :id"
            ),
            {"wkt": f"SRID=4326;{payload.home_location.to_wkt()}", "id": user.id},
        )

    await session.commit()
    await session.refresh(user)
    return UserOut(**serialize_user(user))


@router.get(
    "/fx-rates",
    tags=["auth"],
    summary="Conversion rates into UZS",
    description=(
        "Every sum is stored in UZS. The client uses these to render a price in "
        "the currency it was entered in, and to preview a conversion before "
        "posting."
    ),
)
async def fx_rates(session: DbSession) -> dict[str, Any]:
    return {"base": "UZS", "rates": await all_rates(session)}
