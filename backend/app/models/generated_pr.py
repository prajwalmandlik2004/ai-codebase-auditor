"""GeneratedPR model."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, Dict, List

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.audit_run import AuditRun


class GeneratedPR(Base):
    __tablename__ = "generated_prs"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    audit_run_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("audit_runs.id", ondelete="CASCADE"), index=True
    )
    finding_ids: Mapped[List[uuid.UUID]] = mapped_column(
        ARRAY(PGUUID(as_uuid=True)), default=list, nullable=False
    )
    github_pr_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    github_pr_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    branch_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    # draft / pushed / failed
    status: Mapped[str] = mapped_column(String(32), default="draft", nullable=False)
    diff: Mapped[str | None] = mapped_column(Text, nullable=True)
    diff_stats: Mapped[Dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    # Full new contents of each changed file, keyed by repo-relative path. Used when pushing.
    modified_files: Mapped[Dict[str, str] | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    audit_run: Mapped["AuditRun"] = relationship("AuditRun", back_populates="generated_prs")
