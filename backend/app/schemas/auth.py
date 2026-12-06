"""Request and response models for Vesper authentication."""
from typing import Literal

from pydantic import BaseModel, EmailStr


UserRole = Literal["user", "admin"]


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class AuthenticatedUser(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthenticatedUser
