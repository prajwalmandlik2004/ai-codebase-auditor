"""Repository schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ConnectRepoRequest(BaseModel):
    """Connect a repo either by full URL or by owner/repo pair."""

    github_repo_url: Optional[str] = None
    owner: Optional[str] = None
    repo: Optional[str] = None

    @model_validator(mode="after")
    def _require_one(self) -> "ConnectRepoRequest":
        if not self.github_repo_url and not (self.owner and self.repo):
            raise ValueError("Provide either github_repo_url or both owner and repo")
        return self


class RepoAuditSummary(BaseModel):
    last_audit_id: Optional[uuid.UUID] = None
    last_status: Optional[str] = None
    last_score: Optional[int] = None
    last_audit_at: Optional[datetime] = None
    total_audits: int = 0
    total_findings: int = 0


class RepoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    default_branch: str
    language: Optional[str] = None
    is_active: bool
    github_repo_id: Optional[int] = None
    last_audit_at: Optional[datetime] = None
    created_at: datetime
    audit_summary: Optional[RepoAuditSummary] = None


class RepoDetailResponse(RepoResponse):
    html_url: Optional[str] = Field(default=None, description="GitHub repository URL")
