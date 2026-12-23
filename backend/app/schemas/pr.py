"""Refactor / PR schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class RefactorRequest(BaseModel):
    finding_ids: List[uuid.UUID] = Field(..., min_length=1)


class FileDiff(BaseModel):
    file_path: str
    original: str
    modified: str
    diff: str
    breaking_change: bool = False
    change_summary: str = ""


class RefactorResponse(BaseModel):
    pr_id: uuid.UUID
    title: str
    body: str
    branch_name: str
    file_diffs: List[FileDiff]
    diff_stats: Dict[str, Any]


class PushPRResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pr_id: uuid.UUID
    github_pr_number: Optional[int] = None
    github_pr_url: Optional[str] = None
    status: str
    message: str


class GeneratedPRResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    audit_run_id: uuid.UUID
    finding_ids: List[uuid.UUID]
    github_pr_number: Optional[int] = None
    github_pr_url: Optional[str] = None
    branch_name: Optional[str] = None
    title: str
    body: str
    status: str
    diff: Optional[str] = None
    diff_stats: Optional[Dict[str, Any]] = None
    created_at: datetime
