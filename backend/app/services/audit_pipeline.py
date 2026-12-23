"""End-to-end audit pipeline executed as a FastAPI BackgroundTask.

Stages: clone -> parse -> build graph -> per-file analysis -> graph-level analysis -> scoring.
Progress is streamed over SSE and persisted on the AuditRun row at each stage transition.
"""
from __future__ import annotations

import logging
import shutil
import tempfile
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import UUID

from app.config import settings
from app.database import AsyncSessionLocal
from app.models.audit_run import AuditRun
from app.models.file_score import FileScore
from app.models.finding import Finding
from app.models.repository import Repository
from app.models.user import User
from app.parsers.base_parser import ParsedFile
from app.services.analyzer_service import analyzer_service
from app.services.github_service import GitHubError, GitHubService
from app.services.graph_service import graph_service
from app.services.parser_service import ParserService
from app.services.scoring_service import scoring_service
from app.utils.auth import decrypt_token
from app.utils.sse_manager import sse_manager

logger = logging.getLogger(__name__)


async def _publish(
    audit_id: str,
    status: str,
    progress: int,
    message: str,
    current_file: Optional[str] = None,
    overall_score: Optional[int] = None,
    event_type: str = "progress",
) -> None:
    await sse_manager.publish(
        audit_id,
        {
            "type": event_type,
            "audit_run_id": audit_id,
            "status": status,
            "progress": progress,
            "message": message,
            "current_file": current_file,
            "overall_score": overall_score,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


async def _update_run(
    audit_id: UUID,
    **fields: object,
) -> None:
    async with AsyncSessionLocal() as session:
        run = await session.get(AuditRun, audit_id)
        if run is None:
            return
        for key, value in fields.items():
            setattr(run, key, value)
        await session.commit()


async def run_audit_pipeline(audit_run_id: UUID, repo_id: UUID) -> None:
    """Run the full audit. Any unhandled error marks the run failed and cleans up."""
    audit_id = str(audit_run_id)
    clone_dir: Optional[str] = None

    try:
        repo, access_token = await _load_repo_and_token(repo_id)
        if repo is None:
            raise GitHubError("Repository not found")

        await _update_run(
            audit_run_id,
            status="cloning",
            progress=5,
            started_at=datetime.now(timezone.utc),
        )
        await _publish(audit_id, "cloning", 5, "Cloning repository...")

        owner, name = repo.full_name.split("/", 1)
        github = GitHubService(access_token=access_token)
        try:
            commit_sha = await github.get_head_sha(owner, name, repo.default_branch)
        except GitHubError:
            commit_sha = None
        await _update_run(audit_run_id, commit_sha=commit_sha)

        clone_dir = tempfile.mkdtemp(prefix="auditor-", dir=_ensure_temp_root())
        repo_root = await github.download_repo_tarball(
            owner, name, commit_sha or repo.default_branch, clone_dir
        )

        # ---- Parse ----
        await _update_run(audit_run_id, status="parsing", progress=15)
        await _publish(audit_id, "parsing", 15, "Parsing source files...")

        parser_service = ParserService(repo_root)
        rel_paths = parser_service.discover_files()
        total_files = len(rel_paths)
        await _update_run(audit_run_id, total_files=total_files)

        sources: Dict[str, str] = {}
        parsed_files: Dict[str, ParsedFile] = {}
        for index, rel in enumerate(rel_paths):
            source = parser_service.read_file(rel)
            if source is None:
                continue
            parsed = parser_service.parse_file(rel, source)
            if parsed is None:
                continue
            sources[rel] = source
            parsed_files[rel] = parsed
            if index % 10 == 0:
                progress = 15 + int((index / max(total_files, 1)) * 20)
                await _publish(
                    audit_id, "parsing", progress, f"Parsing {rel}...", current_file=rel
                )

        # ---- Build graph ----
        await _publish(audit_id, "parsing", 35, "Building dependency graph...")
        await graph_service.clear_repo_graph(str(repo_id))
        await graph_service.build_file_graph(
            str(repo_id), audit_id, parsed_files, sources=sources
        )

        # Precompute dead-function hints per file from the graph.
        dead_functions = await graph_service.find_dead_functions(str(repo_id), audit_id)
        uncalled_by_file: Dict[str, List[str]] = {}
        for entry in dead_functions:
            uncalled_by_file.setdefault(str(entry["file"]), []).append(str(entry["name"]))

        # ---- Per-file analysis ----
        await _update_run(audit_run_id, status="analyzing", progress=40)
        await _publish(audit_id, "analyzing", 40, "Running GPT-4o analysis...")

        all_findings: List[Dict[str, object]] = []
        file_score_payloads: List[Dict[str, object]] = []
        analyzed = 0

        for rel, parsed in parsed_files.items():
            source = sources[rel]
            findings = await analyzer_service.analyze_file(
                rel, source, parsed, uncalled_by_file.get(rel, [])
            )
            for finding in findings:
                finding["file_path"] = rel
            all_findings.extend(findings)

            crit = sum(1 for f in findings if f.get("severity") == "critical")
            score = scoring_service.compute_file_score(parsed, len(findings), crit)
            score["file_path"] = rel
            file_score_payloads.append(score)

            analyzed += 1
            await _update_run(audit_run_id, files_analyzed=analyzed)
            progress = 40 + int((analyzed / max(total_files, 1)) * 45)
            await _publish(
                audit_id, "analyzing", min(progress, 85), f"Analyzing {rel}...", current_file=rel
            )

        # ---- Graph-level analysis ----
        await _publish(audit_id, "analyzing", 88, "Analyzing dependency cycles...")
        cycles = await graph_service.find_circular_deps(str(repo_id), audit_id)
        cycle_findings = await analyzer_service.analyze_cycles(cycles)
        for finding in cycle_findings:
            finding.setdefault("file_path", finding.get("file_path") or (cycles[0][0] if cycles else "<repo>"))
        all_findings.extend(cycle_findings)

        # ---- Scoring + persistence ----
        await _publish(audit_id, "analyzing", 92, "Computing scores...")
        overall_score = scoring_service.compute_overall_score(
            total_files, all_findings, file_score_payloads
        )
        summary = scoring_service.build_summary(all_findings, overall_score, total_files)

        await _persist_results(audit_run_id, all_findings, file_score_payloads)
        await _mark_repo_audited(repo_id)

        await _update_run(
            audit_run_id,
            status="complete",
            progress=100,
            overall_score=overall_score,
            summary=summary,
            completed_at=datetime.now(timezone.utc),
        )
        await _publish(
            audit_id,
            "complete",
            100,
            "Audit complete.",
            overall_score=overall_score,
            event_type="complete",
        )
    except Exception as exc:  # noqa: BLE001 - top-level guard, must never propagate
        logger.exception("Audit pipeline failed for %s", audit_id)
        await _update_run(
            audit_run_id,
            status="failed",
            error_message=str(exc)[:2000],
            completed_at=datetime.now(timezone.utc),
        )
        await _publish(
            audit_id, "failed", 100, f"Audit failed: {exc}", event_type="failed"
        )
    finally:
        if clone_dir:
            shutil.rmtree(clone_dir, ignore_errors=True)


def _ensure_temp_root() -> str:
    import os

    os.makedirs(settings.temp_clone_dir, exist_ok=True)
    return settings.temp_clone_dir


async def _load_repo_and_token(
    repo_id: UUID,
) -> tuple[Optional[Repository], Optional[str]]:
    async with AsyncSessionLocal() as session:
        repo = await session.get(Repository, repo_id)
        if repo is None:
            return None, None
        user = await session.get(User, repo.user_id)
        token = None
        if user and user.github_access_token:
            token = decrypt_token(user.github_access_token)
        return repo, token


async def _persist_results(
    audit_run_id: UUID,
    findings: List[Dict[str, object]],
    file_scores: List[Dict[str, object]],
) -> None:
    async with AsyncSessionLocal() as session:
        for finding in findings:
            session.add(
                Finding(
                    audit_run_id=audit_run_id,
                    file_path=str(finding.get("file_path", "<repo>"))[:1024],
                    line_start=finding.get("line_start"),
                    line_end=finding.get("line_end"),
                    category=str(finding.get("category", "smell")),
                    severity=str(finding.get("severity", "info")),
                    title=str(finding.get("title", "Finding"))[:512],
                    description=str(finding.get("description", "")),
                    suggestion=finding.get("suggestion"),
                    code_snippet=finding.get("code_snippet"),
                    cwe_id=finding.get("cwe_id"),
                    confidence=float(finding.get("confidence", 0.8) or 0.8),
                )
            )
        for fs in file_scores:
            session.add(
                FileScore(
                    audit_run_id=audit_run_id,
                    file_path=str(fs["file_path"])[:1024],
                    complexity_score=float(fs["complexity_score"]),
                    maintainability_score=float(fs["maintainability_score"]),
                    lines_of_code=int(fs["lines_of_code"]),
                    function_count=int(fs["function_count"]),
                    dependency_count=int(fs["dependency_count"]),
                )
            )
        await session.commit()


async def _mark_repo_audited(repo_id: UUID) -> None:
    async with AsyncSessionLocal() as session:
        repo = await session.get(Repository, repo_id)
        if repo is not None:
            repo.last_audit_at = datetime.now(timezone.utc)
            await session.commit()
