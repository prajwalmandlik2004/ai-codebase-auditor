"""Graph router: full dependency graph, cycles, hotspots (from Neo4j)."""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_run import AuditRun
from app.models.repository import Repository
from app.models.user import User
from app.routers.deps import get_current_user
from app.schemas.graph import (
    CyclePath,
    CyclesResponse,
    DependencyGraphResponse,
    GraphEdge,
    GraphNode,
    Hotspot,
    HotspotsResponse,
)
from app.services.graph_service import graph_service

router = APIRouter(tags=["graph"])


async def _resolve(db: AsyncSession, audit_id: uuid.UUID, user: User) -> AuditRun:
    audit = await db.get(AuditRun, audit_id)
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit not found")
    repo = await db.get(Repository, audit.repo_id)
    if repo is None or repo.user_id != user.id:
        raise HTTPException(status_code=404, detail="Audit not found")
    return audit


@router.get("/audits/{audit_id}/graph", response_model=DependencyGraphResponse)
async def get_graph(
    audit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> DependencyGraphResponse:
    audit = await _resolve(db, audit_id, current_user)
    repo_id = str(audit.repo_id)
    audit_key = str(audit_id)

    # Fetch the graph and cycle detection independently: cycle detection is the expensive part,
    # so if it fails or times out we still return the graph (just without cycle highlighting).
    try:
        raw = await graph_service.get_full_graph(repo_id, audit_key)
    except Exception:
        raw = {"nodes": [], "edges": []}

    try:
        cycles = await graph_service.find_circular_deps(repo_id, audit_key)
    except Exception:
        cycles = []

    cycle_files = {f for cycle in cycles for f in cycle}
    cycle_edges = set()
    for cycle in cycles:
        for i in range(len(cycle)):
            cycle_edges.add((cycle[i], cycle[(i + 1) % len(cycle)]))

    nodes = [
        GraphNode(
            id=str(n["id"]),
            label=str(n["id"]).split("/")[-1],
            type=n.get("language") or "other",
            size=max(1, int(n.get("dependents", 0)) + 1),
            findings_count=int(n.get("findings_count", 0) or 0),
            lines_of_code=int(n.get("loc", 0) or 0),
            in_cycle=str(n["id"]) in cycle_files,
        )
        for n in raw["nodes"]
    ]
    edges = [
        GraphEdge(
            source=str(e["source"]),
            target=str(e["target"]),
            is_circular=(str(e["source"]), str(e["target"])) in cycle_edges,
        )
        for e in raw["edges"]
    ]
    return DependencyGraphResponse(nodes=nodes, edges=edges)


@router.get("/audits/{audit_id}/graph/cycles", response_model=CyclesResponse)
async def get_cycles(
    audit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CyclesResponse:
    audit = await _resolve(db, audit_id, current_user)
    try:
        cycles = await graph_service.find_circular_deps(str(audit.repo_id), str(audit_id))
    except Exception:
        cycles = []
    paths = [CyclePath(files=c, length=len(c)) for c in cycles]
    return CyclesResponse(cycles=paths, total=len(paths))


@router.get("/audits/{audit_id}/graph/hotspots", response_model=HotspotsResponse)
async def get_hotspots(
    audit_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> HotspotsResponse:
    audit = await _resolve(db, audit_id, current_user)
    try:
        rows = await graph_service.find_hotspots(str(audit.repo_id), str(audit_id), limit=20)
    except Exception:
        rows = []
    hotspots = [
        Hotspot(
            file_path=str(r["file_path"]),
            incoming_imports=int(r.get("incoming_imports", 0) or 0),
            outgoing_imports=int(r.get("outgoing_imports", 0) or 0),
            findings_count=int(r.get("findings_count", 0) or 0),
        )
        for r in rows
    ]
    return HotspotsResponse(hotspots=hotspots)
