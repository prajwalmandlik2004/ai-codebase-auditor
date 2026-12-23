"""Auth router: GitHub OAuth token exchange + current-user endpoint."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.auth import GitHubAuthRequest, TokenResponse, UserResponse
from app.services.github_service import GitHubError, GitHubService
from app.utils.auth import create_access_token, encrypt_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/github", response_model=TokenResponse)
async def github_auth(
    payload: GitHubAuthRequest,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Exchange a GitHub OAuth code or access token for an application JWT.

    Creates the user on first login and updates their profile + encrypted token thereafter.
    """
    if not payload.code and not payload.access_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either 'code' or 'access_token'",
        )

    service = GitHubService()
    try:
        access_token = payload.access_token
        if not access_token and payload.code:
            access_token = await service.exchange_oauth_code(payload.code)
        service = GitHubService(access_token=access_token)
        gh_user = await service.get_authenticated_user()
    except GitHubError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    github_id = int(gh_user["id"])
    result = await db.execute(select(User).where(User.github_id == github_id))
    user = result.scalar_one_or_none()

    if user is None:
        user = User(
            github_id=github_id,
            username=gh_user.get("login", "unknown"),
            email=gh_user.get("email"),
            avatar_url=gh_user.get("avatar_url"),
            github_access_token=encrypt_token(access_token or ""),
        )
        db.add(user)
    else:
        user.username = gh_user.get("login", user.username)
        user.email = gh_user.get("email", user.email)
        user.avatar_url = gh_user.get("avatar_url", user.avatar_url)
        if access_token:
            user.github_access_token = encrypt_token(access_token)

    await db.commit()
    await db.refresh(user)

    jwt_token = create_access_token(str(user.id))
    return TokenResponse(
        access_token=jwt_token,
        user=UserResponse.model_validate(user),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
