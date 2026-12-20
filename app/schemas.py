"""Pydantic request and response schemas for authentication."""

import re

from pydantic import BaseModel, Field, field_validator

USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,32}$")


class CredentialsRequest(BaseModel):
    """Shared username + password payload for register and login."""

    username: str = Field(..., min_length=3, max_length=32)
    password: str = Field(..., min_length=8, max_length=128)

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        cleaned = value.strip()
        if not USERNAME_PATTERN.match(cleaned):
            raise ValueError(
                "Username must be 3-32 characters using only letters, numbers, '_' or '-'."
            )
        return cleaned


class UserResponse(BaseModel):
    """Public user representation returned to clients."""

    id: int
    username: str
    created_at: str


class AuthResponse(BaseModel):
    """Response returned after successful registration or login."""

    message: str
    user: UserResponse


class MessageResponse(BaseModel):
    """Generic status message response."""

    message: str
