"""Repositories router: connect, list, detail, disconnect."""
from __future__ import annotations

import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.finding import Finding
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.repo import (
    ConnectRepoRequest,
    RepoAuditSummary,
    RepoDetailResponse,
    RepoResponse,
)
from app.services.github_service import GitHubError, GitHubService
from app.utils.auth import decrypt_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/repos", tags=["repos"])


async def _build_audit_summary(
    db: AsyncSession, repo_id: uuid.UUID
) -> RepoAuditSummary:
    last_run = (
        await db.execute(
            select(AuditRun)
            .where(AuditRun.repo_id == repo_id)
            .order_by(AuditRun.created_at.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    total_audits = (
        await db.execute(
            select(func.count(AuditRun.id)).where(AuditRun.repo_id == repo_id)
        )
    ).scalar_one()

    total_findings = (
        await db.execute(
            select(func.count(Finding.id))
            .join(AuditRun, Finding.audit_run_id == AuditRun.id)
            .where(AuditRun.repo_id == repo_id)
        )
    ).scalar_one()

    summary = RepoAuditSummary(total_audits=total_audits, total_findings=total_findings)
    if last_run is not None:
        summary.last_audit_id = last_run.id
        summary.last_status = last_run.status
        summary.last_score = last_run.overall_score
        summary.last_audit_at = last_run.completed_at or last_run.created_at
    return summary


@router.get("", response_model=list[RepoResponse])
async def list_repos(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[RepoResponse]:
    result = await db.execute(
        select(Repository)
        .where(Repository.user_id == current_user.id, Repository.is_active.is_(True))
        .order_by(Repository.created_at.desc())
    )
    repos = result.scalars().all()
    responses: list[RepoResponse] = []
    for repo in repos:
        resp = RepoResponse.model_validate(repo)
        resp.audit_summary = await _build_audit_summary(db, repo.id)
        responses.append(resp)
    return responses


@router.post("/connect", response_model=RepoResponse, status_code=status.HTTP_201_CREATED)
async def connect_repo(
    payload: ConnectRepoRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RepoResponse:
    token = decrypt_token(current_user.github_access_token or "")
    service = GitHubService(access_token=token)
    try:
        owner, repo_name = service.parse_repo_identifier(
            payload.github_repo_url, payload.owner, payload.repo
        )
        gh_repo = await service.get_repo(owner, repo_name)
    except GitHubError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc

    full_name = gh_repo["full_name"]
    existing = (
        await db.execute(
            select(Repository).where(
                Repository.user_id == current_user.id,
                Repository.full_name == full_name,
            )
        )
    ).scalar_one_or_none()

    if existing is not None:
        existing.is_active = True
        existing.default_branch = gh_repo.get("default_branch", "main")
        existing.language = gh_repo.get("language")
        await db.commit()
        await db.refresh(existing)
        resp = RepoResponse.model_validate(existing)
        resp.audit_summary = await _build_audit_summary(db, existing.id)
        return resp

    repo = Repository(
        user_id=current_user.id,
        github_repo_id=gh_repo.get("id"),
        full_name=full_name,
        default_branch=gh_repo.get("default_branch", "main"),
        language=gh_repo.get("language"),
        is_active=True,
    )
    db.add(repo)
    await db.commit()
    await db.refresh(repo)
    resp = RepoResponse.model_validate(repo)
    resp.audit_summary = await _build_audit_summary(db, repo.id)
    return resp


async def _get_owned_repo(
    db: AsyncSession, repo_id: uuid.UUID, user: User
) -> Repository:
    repo = await db.get(Repository, repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Repository not found"
        )
    return repo


@router.get("/{repo_id}", response_model=RepoDetailResponse)
async def get_repo(
    repo_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RepoDetailResponse:
    repo = await _get_owned_repo(db, repo_id, current_user)
    resp = RepoDetailResponse.model_validate(repo)
    resp.audit_summary = await _build_audit_summary(db, repo.id)
    resp.html_url = f"https://github.com/{repo.full_name}"
    return resp


@router.delete(
    "/{repo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
)
async def disconnect_repo(
    repo_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    repo = await _get_owned_repo(db, repo_id, current_user)
    repo.is_active = False
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
