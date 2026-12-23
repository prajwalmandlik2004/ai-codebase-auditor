"""Auth-related schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class GitHubAuthRequest(BaseModel):
    """Payload for exchanging a GitHub OAuth artifact for an app JWT.

    The frontend (NextAuth) may forward either the raw OAuth ``code`` or, more commonly, the
    GitHub ``access_token`` it already obtained. At least one must be provided.
    """

    code: Optional[str] = Field(default=None, description="GitHub OAuth authorization code")
    access_token: Optional[str] = Field(
        default=None, description="GitHub access token obtained by NextAuth"
    )


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    github_id: int
    username: str
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
