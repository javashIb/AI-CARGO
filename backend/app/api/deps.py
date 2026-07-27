"""Shared FastAPI dependencies: authentication and role-based access."""

from __future__ import annotations

from collections.abc import Callable, Coroutine
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.errors import ForbiddenError, UnauthorizedError
from app.models.enums import UserRole
from app.models.user import User
from app.services.auth import decode_token

# auto_error=False so a missing header raises our envelope, not FastAPI's.
bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User:
    """Resolve the bearer token to a live, active user."""
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Avtorizatsiya talab qilinadi", code="NOT_AUTHENTICATED")

    user_id = decode_token(credentials.credentials, "access")
    user = (
        await session.execute(select(User).where(User.id == user_id))
    ).scalar_one_or_none()

    if user is None:
        raise UnauthorizedError("Foydalanuvchi topilmadi", code="USER_NOT_FOUND")
    if not user.is_active:
        raise UnauthorizedError("Hisob faol emas", code="ACCOUNT_INACTIVE")

    return user


async def get_optional_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> User | None:
    """Same as `get_current_user` but tolerates anonymous callers.

    Used by the public landing page, which shows live platform stats to
    visitors who have not signed in.
    """
    if credentials is None or not credentials.credentials:
        return None
    try:
        return await get_current_user(credentials, session)
    except UnauthorizedError:
        return None


CurrentUser = Annotated[User, Depends(get_current_user)]
OptionalUser = Annotated[User | None, Depends(get_optional_user)]
DbSession = Annotated[AsyncSession, Depends(get_session)]


def require_roles(
    *roles: UserRole,
) -> Callable[[User], Coroutine[Any, Any, User]]:
    """Dependency factory enforcing that the caller holds at least one role.

    Users are multi-role by design (`roles` is an array), so this tests
    membership — never equality. One account can legitimately ship and haul.
    """
    allowed = set(roles)

    async def dependency(user: CurrentUser) -> User:
        held = {
            role if isinstance(role, UserRole) else UserRole(str(role))
            for role in user.roles
        }
        if UserRole.ADMIN in held or held & allowed:
            return user
        wanted = ", ".join(sorted(role.value for role in allowed))
        raise ForbiddenError(
            f"Bu amal uchun quyidagi rol talab qilinadi: {wanted}",
            code="INSUFFICIENT_ROLE",
        )

    return dependency
