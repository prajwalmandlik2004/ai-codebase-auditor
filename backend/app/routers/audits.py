"""Audits router: trigger, list, detail, and SSE progress stream."""
from __future__ import annotations

import uuid

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Query,
    status,
)
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sse_starlette.sse import EventSourceResponse

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.audit import (
    AuditListResponse,
    AuditRunResponse,
    AuditTriggerResponse,
)
from app.services.audit_pipeline import run_audit_pipeline
from app.utils.sse_manager import sse_manager

router = APIRouter(tags=["audits"])


async def _owned_repo(db: AsyncSession, repo_id: uuid.UUID, user: User) -> Repository:
    repo = await db.get(Repository, repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo


async def _owned_audit(db: AsyncSession, audit_id: uuid.UUID, user: User) -> AuditRun:
    audit = await db.get(AuditRun, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    repo = await db.get(Repository, audit.repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit


@router.post(
    "/repos/{repo_id}/audit",
    response_model=AuditTriggerResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_audit(
    repo_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AuditTriggerResponse:
    repo = await _owned_repo(db, repo_id, current_user)

    audit = AuditRun(repo_id=repo.id, trigger_type="manual", status="queued", progress=0)
    db.add(audit)
    await db.commit()
    await db.refresh(audit)

    background_tasks.add_task(run_audit_pipeline, audit.id, repo.id)

    return AuditTriggerResponse(
        audit_run_id=audit.id,
        status="queued",
        message="Audit queued. Subscribe to the stream endpoint for live progress.",
    )


@router.get("/repos/{repo_id}/audits", response_model=AuditListResponse)
async def list_audits(
    repo_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AuditListResponse:
    await _owned_repo(db, repo_id, current_user)

    total = (
        await db.execute(
            select(func.count(AuditRun.id)).where(AuditRun.repo_id == repo_id)
        )
    ).scalar_one()

    result = await db.execute(
        select(AuditRun)
        .where(AuditRun.repo_id == repo_id)
        .order_by(AuditRun.created_at.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    items = [AuditRunResponse.model_validate(a) for a in result.scalars().all()]
    return AuditListResponse(items=items, total=total, page=page, per_page=per_page)


@router.get("/audits/{audit_id}", response_model=AuditRunResponse)
async def get_audit(
    audit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> AuditRunResponse:
    audit = await _owned_audit(db, audit_id, current_user)
    return AuditRunResponse.model_validate(audit)


@router.get("/audits/{audit_id}/stream")
async def stream_audit(
    audit_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> EventSourceResponse:
    """SSE endpoint streaming audit progress.

    Note: EventSource cannot send Authorization headers, so this endpoint is read-only and
    keyed by the (unguessable) audit UUID. It only emits progress metadata, never code.
    """
    audit = await db.get(AuditRun, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")

    async def event_generator():
        # If the audit already finished, emit a terminal event and stop.
        if audit.status in ("complete", "failed"):
            yield {
                "event": audit.status,
                "data": (
                    '{"type": "%s", "audit_run_id": "%s", "status": "%s", '
                    '"progress": %d, "message": "Audit %s", "overall_score": %s}'
                )
                % (
                    audit.status,
                    str(audit.id),
                    audit.status,
                    audit.progress,
                    audit.status,
                    "null" if audit.overall_score is None else str(audit.overall_score),
                ),
            }
            return
        async for event in sse_manager.stream(str(audit_id)):
            yield event

    return EventSourceResponse(event_generator())
