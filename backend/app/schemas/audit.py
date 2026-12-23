"""Audit run schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


class AuditTriggerResponse(BaseModel):
    audit_run_id: uuid.UUID
    status: str
    message: str


class AuditRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    repo_id: uuid.UUID
    commit_sha: Optional[str] = None
    trigger_type: str
    status: str
    progress: int
    total_files: int
    files_analyzed: int
    overall_score: Optional[int] = None
    summary: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime


class AuditListResponse(BaseModel):
    items: List[AuditRunResponse]
    total: int
    page: int
    per_page: int


class ProgressEvent(BaseModel):
    """SSE event payload shape."""

    type: str  # progress / complete / failed
    audit_run_id: str
    status: str
    progress: int
    message: str
    current_file: Optional[str] = None
    overall_score: Optional[int] = None
    timestamp: str
