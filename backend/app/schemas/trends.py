"""Trend / scoring schemas."""
from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ScorePoint(BaseModel):
    audit_id: str
    date: datetime
    score: Optional[int] = None
    status: str
    total_findings: int = 0


class TrendsResponse(BaseModel):
    points: List[ScorePoint]
    trend_direction: str  # up / down / flat
    delta: int = 0


class FileComplexityPoint(BaseModel):
    audit_id: str
    date: datetime
    complexity_score: float
    maintainability_score: float


class FileTrend(BaseModel):
    file_path: str
    points: List[FileComplexityPoint]
    latest_complexity: float
    delta: float


class FileTrendsResponse(BaseModel):
    files: List[FileTrend]
    most_improved: List[str]
    most_degraded: List[str]
