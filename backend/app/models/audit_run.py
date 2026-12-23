"""AuditRun model."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.file_score import FileScore
    from app.models.finding import Finding
    from app.models.generated_pr import GeneratedPR
    from app.models.repository import Repository


class AuditRun(Base):
    __tablename__ = "audit_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    repo_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("repositories.id", ondelete="CASCADE"), index=True
    )
    commit_sha: Mapped[str | None] = mapped_column(String(64), nullable=True)
    trigger_type: Mapped[str] = mapped_column(String(32), default="manual", nullable=False)
    # queued / cloning / parsing / analyzing / complete / failed
    status: Mapped[str] = mapped_column(String(32), default="queued", nullable=False, index=True)
    progress: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_files: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    files_analyzed: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    summary: Mapped[Dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    repository: Mapped["Repository"] = relationship("Repository", back_populates="audit_runs")
    findings: Mapped[List["Finding"]] = relationship(
        "Finding", back_populates="audit_run", cascade="all, delete-orphan"
    )
    file_scores: Mapped[List["FileScore"]] = relationship(
        "FileScore", back_populates="audit_run", cascade="all, delete-orphan"
    )
    generated_prs: Mapped[List["GeneratedPR"]] = relationship(
        "GeneratedPR", back_populates="audit_run", cascade="all, delete-orphan"
    )
