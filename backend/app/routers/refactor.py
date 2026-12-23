"""Refactor router: generate fixes (diff) and push a PR to GitHub."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.finding import Finding
from app.models.generated_pr import GeneratedPR
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.pr import (
    FileDiff,
    PushPRResponse,
    RefactorRequest,
    RefactorResponse,
)
from app.services.github_service import GitHubError, GitHubService
from app.services.refactor_service import refactor_service
from app.utils.auth import decrypt_token

router = APIRouter(tags=["refactor"])


async def _audit_repo_for_user(
    db: AsyncSession, audit_id: uuid.UUID, user: User
) -> tuple[AuditRun, Repository]:
    audit = await db.get(AuditRun, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    repo = await db.get(Repository, audit.repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit, repo


@router.post("/audits/{audit_id}/refactor", response_model=RefactorResponse)
async def generate_refactor(
    audit_id: uuid.UUID,
    payload: RefactorRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> RefactorResponse:
    audit, repo = await _audit_repo_for_user(db, audit_id, current_user)

    result = await db.execute(
        select(Finding).where(
            Finding.id.in_(payload.finding_ids),
            Finding.audit_run_id == audit_id,
        )
    )
    findings = result.scalars().all()
    if not findings:
        raise HTTPException(status_code=404, detail="No matching findings found")

    finding_dicts = [
        {
            "file_path": f.file_path,
            "title": f.title,
            "category": f.category,
            "severity": f.severity,
            "description": f.description,
            "suggestion": f.suggestion,
            "line_start": f.line_start,
            "line_end": f.line_end,
        }
        for f in findings
        if f.file_path and not f.file_path.startswith("<")
    ]
    if not finding_dicts:
        raise HTTPException(
            status_code=400, detail="Selected findings are not tied to editable files"
        )

    token = decrypt_token(current_user.github_access_token or "")
    generated = await refactor_service.generate_fixes(
        repo_full_name=repo.full_name,
        default_branch=repo.default_branch,
        commit_sha=audit.commit_sha,
        access_token=token,
        findings=finding_dicts,
    )

    if not generated["file_diffs"]:
        raise HTTPException(
            status_code=422,
            detail="Could not generate a safe fix for the selected findings",
        )

    branch_name = _branch_name()
    pr = GeneratedPR(
        audit_run_id=audit_id,
        finding_ids=[f.id for f in findings],
        title=generated["title"],
        body=generated["body"],
        branch_name=branch_name,
        status="draft",
        diff="\n".join(d["diff"] for d in generated["file_diffs"]),
        diff_stats=generated["diff_stats"],
        modified_files={d["file_path"]: d["modified"] for d in generated["file_diffs"]},
    )
    db.add(pr)
    await db.commit()
    await db.refresh(pr)

    return RefactorResponse(
        pr_id=pr.id,
        title=pr.title,
        body=pr.body,
        branch_name=branch_name,
        file_diffs=[FileDiff(**d) for d in generated["file_diffs"]],
        diff_stats=generated["diff_stats"],
    )


def _branch_name() -> str:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"auditor/refactor-{stamp}"


@router.post("/prs/{pr_id}/push", response_model=PushPRResponse)
async def push_pr(
    pr_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> PushPRResponse:
    pr = await db.get(GeneratedPR, pr_id)
    if pr is None:
        raise HTTPException(status_code=404, detail="PR not found")
    _, repo = await _audit_repo_for_user(db, pr.audit_run_id, current_user)

    if pr.status == "pushed":
        return PushPRResponse(
            pr_id=pr.id,
            github_pr_number=pr.github_pr_number,
            github_pr_url=pr.github_pr_url,
            status="pushed",
            message="PR already pushed",
        )

    file_changes = [
        {"path": path, "content": content}
        for path, content in (pr.modified_files or {}).items()
    ]
    if not file_changes:
        raise HTTPException(status_code=422, detail="No file changes to push")

    token = decrypt_token(current_user.github_access_token or "")
    if not token:
        raise HTTPException(status_code=400, detail="No GitHub token available for push")

    owner, name = repo.full_name.split("/", 1)
    service = GitHubService(access_token=token)
    try:
        gh_pr = await service.create_pull_request(
            owner=owner,
            repo=name,
            base_branch=repo.default_branch,
            new_branch=pr.branch_name or _branch_name(),
            title=pr.title,
            body=pr.body,
            file_changes=file_changes,
        )
    except GitHubError as exc:
        pr.status = "failed"
        await db.commit()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    pr.github_pr_number = gh_pr.get("number")
    pr.github_pr_url = gh_pr.get("html_url")
    pr.status = "pushed"
    await db.commit()

    return PushPRResponse(
        pr_id=pr.id,
        github_pr_number=pr.github_pr_number,
        github_pr_url=pr.github_pr_url,
        status="pushed",
        message="Pull request created",
    )
