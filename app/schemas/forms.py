"""Pydantic schemas for request validation."""
from pydantic import BaseModel, EmailStr, Field, field_validator
import re

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,80}$")


class RegisterForm(BaseModel):
    username: str = Field(..., min_length=3, max_length=80)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    csrf_token: str = Field(..., min_length=10)

    @field_validator("username")
    @classmethod
    def username_alnum(cls, v: str) -> str:
        if not _USERNAME_RE.match(v):
            raise ValueError("Username must be 3–80 characters: letters, digits, underscore only.")
        return v


class LoginForm(BaseModel):
    username: str = Field(..., min_length=1, max_length=80)
    password: str = Field(..., min_length=1, max_length=128)
    csrf_token: str = Field(..., min_length=10)


class OtpForm(BaseModel):
    otp: str = Field(..., min_length=6, max_length=6)
    csrf_token: str = Field(..., min_length=10)

    @field_validator("otp")
    @classmethod
    def otp_digits(cls, v: str) -> str:
        if not v.isdigit():
            raise ValueError("OTP must be 6 digits.")
        return v
