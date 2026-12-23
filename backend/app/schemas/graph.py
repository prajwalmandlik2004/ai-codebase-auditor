"""Dependency graph schemas (for D3 consumption)."""
from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel


class GraphNode(BaseModel):
    id: str
    label: str
    type: str  # python / javascript / typescript / config / other
    size: int = 1
    findings_count: int = 0
    lines_of_code: int = 0
    complexity_score: float = 0.0
    in_cycle: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str
    is_circular: bool = False
    kind: str = "imports"


class DependencyGraphResponse(BaseModel):
    nodes: List[GraphNode]
    edges: List[GraphEdge]


class CyclePath(BaseModel):
    files: List[str]
    length: int


class CyclesResponse(BaseModel):
    cycles: List[CyclePath]
    total: int


class Hotspot(BaseModel):
    file_path: str
    incoming_imports: int
    outgoing_imports: int
    findings_count: int = 0


class HotspotsResponse(BaseModel):
    hotspots: List[Hotspot]
