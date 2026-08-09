"""Auth request/response DTOs."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OtpRequestIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"phone": "+998901111111"}]}
    )
    phone: str = Field(min_length=7, max_length=20, description="Uzbek mobile number")


class OtpRequestOut(BaseModel):
    phone: str
    expires_in: int = Field(description="Seconds until the code expires")
    demo_mode: bool
    code: str | None = Field(
        default=None, description="Returned only when DEMO_MODE is enabled"
    )


class OtpVerifyIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"phone": "+998901111111", "code": "000000"}]}
    )
    phone: str = Field(min_length=7, max_length=20)
    code: str = Field(min_length=4, max_length=8)
    #: Which side of the marketplace the caller is joining, chosen during
    #: onboarding. Applied only when this call *creates* the account — an
    #: existing user's roles are never changed by signing in again.
    role: str | None = Field(default=None, max_length=20)


class RefreshIn(BaseModel):
    refresh_token: str


class DemoLoginIn(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"phone": "+998901111111"}]}
    )
    phone: str = Field(description="A seeded demo persona's phone number")


class UserOut(BaseModel):
    id: str
    phone: str
    full_name: str
    company_name: str | None
    roles: list[str]
    locale: str
    rating: float
    rating_count: int
    completed_trips: int
    is_verified: bool
    #: Authoritative verification state. `is_verified` is its boolean shadow,
    #: kept because the web app reads it; the mobile app branches on this.
    verification_status: str = "DRAFT"
    rejection_reason: str | None = None


class TokenPairOut(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut
