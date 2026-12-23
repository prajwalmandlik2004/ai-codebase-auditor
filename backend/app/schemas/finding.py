"""Finding schemas."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class FindingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    audit_run_id: uuid.UUID
    file_path: str
    line_start: Optional[int] = None
    line_end: Optional[int] = None
    category: str
    severity: str
    title: str
    description: str
    suggestion: Optional[str] = None
    code_snippet: Optional[str] = None
    cwe_id: Optional[str] = None
    confidence: float
    is_resolved: bool
    created_at: datetime


class FindingListResponse(BaseModel):
    items: List[FindingResponse]
    total: int
    page: int
    per_page: int
    severity_counts: dict
    category_counts: dict


class FindingUpdateRequest(BaseModel):
    is_resolved: bool
