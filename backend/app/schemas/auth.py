"""Request and response models for Vesper authentication."""
from typing import Literal

from pydantic import BaseModel, Field


UserRole = Literal["user", "admin"]


class LoginRequest(BaseModel):
    # Local demo accounts intentionally use the non-deliverable .local domain.
    # Email verification belongs in a future registration workflow.
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1)


class AuthenticatedUser(BaseModel):
    id: int
    email: str
    display_name: str
    role: UserRole


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthenticatedUser
