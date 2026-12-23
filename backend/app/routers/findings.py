"""Findings router: list/filter, detail, resolve/dismiss."""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.finding import Finding
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.finding import (
    FindingListResponse,
    FindingResponse,
    FindingUpdateRequest,
)

router = APIRouter(tags=["findings"])


async def _audit_for_user(db: AsyncSession, audit_id: uuid.UUID, user: User) -> AuditRun:
    audit = await db.get(AuditRun, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    repo = await db.get(Repository, audit.repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit


@router.get("/audits/{audit_id}/findings", response_model=FindingListResponse)
async def list_findings(
    audit_id: uuid.UUID,
    category: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    file_path: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=25, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FindingListResponse:
    await _audit_for_user(db, audit_id, current_user)

    filters = [Finding.audit_run_id == audit_id]
    if category:
        filters.append(Finding.category == category)
    if severity:
        filters.append(Finding.severity == severity)
    if file_path:
        filters.append(Finding.file_path.ilike(f"%{file_path}%"))

    total = (
        await db.execute(select(func.count(Finding.id)).where(*filters))
    ).scalar_one()

    # Order by severity (critical -> warning -> info) then confidence.
    severity_order = case(
        (Finding.severity == "critical", 0),
        (Finding.severity == "warning", 1),
        (Finding.severity == "info", 2),
        else_=3,
    )
    result = await db.execute(
        select(Finding)
        .where(*filters)
        .order_by(severity_order.asc(), Finding.confidence.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    items = [FindingResponse.model_validate(f) for f in result.scalars().all()]

    # Aggregate counts across the whole audit (not just this page) for the summary bar.
    sev_rows = await db.execute(
        select(Finding.severity, func.count(Finding.id))
        .where(Finding.audit_run_id == audit_id)
        .group_by(Finding.severity)
    )
    severity_counts = {row[0]: row[1] for row in sev_rows.all()}

    cat_rows = await db.execute(
        select(Finding.category, func.count(Finding.id))
        .where(Finding.audit_run_id == audit_id)
        .group_by(Finding.category)
    )
    category_counts = {row[0]: row[1] for row in cat_rows.all()}

    return FindingListResponse(
        items=items,
        total=total,
        page=page,
        per_page=per_page,
        severity_counts=severity_counts,
        category_counts=category_counts,
    )


@router.get("/findings/{finding_id}", response_model=FindingResponse)
async def get_finding(
    finding_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FindingResponse:
    finding = await db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    await _audit_for_user(db, finding.audit_run_id, current_user)
    return FindingResponse.model_validate(finding)


@router.patch("/findings/{finding_id}", response_model=FindingResponse)
async def update_finding(
    finding_id: uuid.UUID,
    payload: FindingUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FindingResponse:
    finding = await db.get(Finding, finding_id)
    if finding is None:
        raise HTTPException(status_code=404, detail="Finding not found")
    await _audit_for_user(db, finding.audit_run_id, current_user)
    finding.is_resolved = payload.is_resolved
    await db.commit()
    await db.refresh(finding)
    return FindingResponse.model_validate(finding)
