"""Trends router: score history and per-file complexity over audit runs."""
from __future__ import annotations

import uuid
from collections import defaultdict
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.file_score import FileScore
from app.models.finding import Finding
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.trends import (
    FileComplexityPoint,
    FileTrend,
    FileTrendsResponse,
    ScorePoint,
    TrendsResponse,
)
from app.services.scoring_service import scoring_service

router = APIRouter(prefix="/repos", tags=["trends"])


async def _owned_repo(db: AsyncSession, repo_id: uuid.UUID, user: User) -> Repository:
    repo = await db.get(Repository, repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Repository not found")
    return repo


@router.get("/{repo_id}/trends", response_model=TrendsResponse)
async def get_trends(
    repo_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> TrendsResponse:
    await _owned_repo(db, repo_id, current_user)

    result = await db.execute(
        select(AuditRun)
        .where(AuditRun.repo_id == repo_id, AuditRun.status == "complete")
        .order_by(AuditRun.created_at.asc())
    )
    runs = result.scalars().all()

    points: List[ScorePoint] = []
    scores: List[int] = []
    for run in runs:
        finding_count = (
            await db.execute(
                select(func.count(Finding.id)).where(Finding.audit_run_id == run.id)
            )
        ).scalar_one()
        points.append(
            ScorePoint(
                audit_id=str(run.id),
                date=run.completed_at or run.created_at,
                score=run.overall_score,
                status=run.status,
                total_findings=finding_count,
            )
        )
        if run.overall_score is not None:
            scores.append(run.overall_score)

    trend = scoring_service.trend_direction(scores)
    return TrendsResponse(
        points=points,
        trend_direction=trend["trend_direction"],
        delta=trend["delta"],
    )


@router.get("/{repo_id}/trends/files", response_model=FileTrendsResponse)
async def get_file_trends(
    repo_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FileTrendsResponse:
    await _owned_repo(db, repo_id, current_user)

    result = await db.execute(
        select(AuditRun)
        .where(AuditRun.repo_id == repo_id, AuditRun.status == "complete")
        .order_by(AuditRun.created_at.asc())
    )
    runs = result.scalars().all()
    run_dates = {run.id: (run.completed_at or run.created_at) for run in runs}
    run_ids = list(run_dates.keys())

    by_file: Dict[str, List[FileComplexityPoint]] = defaultdict(list)
    if run_ids:
        scores_result = await db.execute(
            select(FileScore).where(FileScore.audit_run_id.in_(run_ids))
        )
        # Preserve chronological order using run order index.
        order = {rid: idx for idx, rid in enumerate(run_ids)}
        rows = sorted(
            scores_result.scalars().all(),
            key=lambda fs: order.get(fs.audit_run_id, 0),
        )
        for fs in rows:
            by_file[fs.file_path].append(
                FileComplexityPoint(
                    audit_id=str(fs.audit_run_id),
                    date=run_dates.get(fs.audit_run_id),
                    complexity_score=fs.complexity_score,
                    maintainability_score=fs.maintainability_score,
                )
            )

    file_trends: List[FileTrend] = []
    for path, pts in by_file.items():
        latest = pts[-1].complexity_score if pts else 0.0
        delta = (pts[-1].complexity_score - pts[0].complexity_score) if len(pts) > 1 else 0.0
        file_trends.append(
            FileTrend(
                file_path=path,
                points=pts,
                latest_complexity=latest,
                delta=round(delta, 2),
            )
        )

    # Most improved = largest complexity decrease (negative delta); degraded = largest increase.
    improved = sorted(file_trends, key=lambda ft: ft.delta)[:5]
    degraded = sorted(file_trends, key=lambda ft: ft.delta, reverse=True)[:5]

    return FileTrendsResponse(
        files=file_trends,
        most_improved=[ft.file_path for ft in improved if ft.delta < 0],
        most_degraded=[ft.file_path for ft in degraded if ft.delta > 0],
    )
