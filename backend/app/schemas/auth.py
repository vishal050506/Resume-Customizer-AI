from datetime import datetime

from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    """Payload for registering a new user account."""

    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    """Payload for authenticating an existing user."""

    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class UserResponse(BaseModel):
    """Public user profile returned by auth endpoints."""

    id: str
    email: str
    full_name: str
    created_at: datetime


class TokenResponse(BaseModel):
    """JWT access token and user profile response."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
