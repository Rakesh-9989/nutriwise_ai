import re
from typing import Literal, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.]{3,30}$")


def normalize_mobile(value: str) -> str:
    """Strip outer spaces and validate that a mobile number has 10-15 digits."""
    cleaned = value.strip()
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 10 or len(digits) > 15:
        raise ValueError("Mobile number must contain between 10 and 15 digits.")
    return cleaned


class RegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    mobile_number: str = Field(min_length=10, max_length=20)
    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: Optional[str] = Field(default="prefer_not_to_say", max_length=40)
    username: Optional[str] = Field(default=None, max_length=30)
    password: str = Field(min_length=6, max_length=128)
    confirm_password: str = Field(min_length=6, max_length=128)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        trimmed = v.strip()
        if len(trimmed) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return trimmed

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: Optional[str]) -> Optional[str]:
        if v is None or not v.strip():
            return None
        trimmed = v.strip()
        if not USERNAME_PATTERN.match(trimmed):
            raise ValueError(
                "Username must be 3-30 characters using letters, numbers, underscores, or dots."
            )
        return trimmed

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        return normalize_mobile(v)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Password and Confirm Password must match.")
        return self


class LoginRequest(BaseModel):
    """Payload for User or Admin login."""

    identifier: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=1, max_length=128)
    login_type: Literal["user", "admin"] = "user"


class ForgotPasswordRequest(BaseModel):
    """Payload for resetting a forgotten password after verifying account identity."""

    identifier: str = Field(min_length=2, max_length=120)
    mobile_number: str = Field(min_length=10, max_length=20)
    new_password: str = Field(min_length=6, max_length=128)
    confirm_password: str = Field(min_length=6, max_length=128)

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        return normalize_mobile(v)

    @model_validator(mode="after")
    def passwords_match(self):
        if self.new_password != self.confirm_password:
            raise ValueError("New password and confirm password must match.")
        return self


class ProfileUpdateRequest(BaseModel):
    """Payload for updating the logged-in user's profile."""

    full_name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    mobile_number: str = Field(min_length=10, max_length=20)
    username: str = Field(min_length=3, max_length=30)
    age: Optional[int] = Field(default=None, ge=1, le=120)
    gender: Optional[str] = Field(default=None, max_length=40)

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        trimmed = v.strip()
        if len(trimmed) < 2:
            raise ValueError("Full name must be at least 2 characters.")
        return trimmed

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        trimmed = v.strip()
        if not USERNAME_PATTERN.match(trimmed):
            raise ValueError(
                "Username must be 3-30 characters using letters, numbers, underscores, or dots."
            )
        return trimmed

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, v: str) -> str:
        return normalize_mobile(v)


class AdminUserUpdateRequest(ProfileUpdateRequest):
    """Payload for an administrator updating any user's profile or role."""

    role: Literal["user", "admin"] = "user"
