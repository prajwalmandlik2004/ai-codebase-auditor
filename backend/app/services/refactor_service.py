"""GPT-4o fix generation and diff creation for selected findings."""
from __future__ import annotations

import logging
import os
import tempfile
from collections import defaultdict
from typing import Dict, List, Optional

from app.ai.client import ai_client
from app.ai.prompts import build_pr_description_prompt, build_refactor_prompt
from app.ai.response_parser import parse_refactor_response
from app.parsers.parser_factory import language_for_path
from app.services.github_service import GitHubService
from app.utils.diff_utils import diff_stats, make_unified_diff, summarize_changes

logger = logging.getLogger(__name__)


class RefactorService:
    """Generates minimal fixes for findings grouped by file, plus a PR title/body."""

    async def generate_fixes(
        self,
        repo_full_name: str,
        default_branch: str,
        commit_sha: Optional[str],
        access_token: Optional[str],
        findings: List[Dict[str, object]],
    ) -> Dict[str, object]:
        """Generate fixes for the given findings.

        ``findings`` items must include ``file_path`` and finding metadata. Returns a dict with
        ``file_diffs``, aggregate ``diff_stats``, and a generated ``title``/``body``.
        """
        by_file: Dict[str, List[Dict[str, object]]] = defaultdict(list)
        for finding in findings:
            by_file[str(finding["file_path"])].append(finding)

        owner, repo = repo_full_name.split("/", 1) if "/" in repo_full_name else (repo_full_name, "")
        sources = await self._load_sources(
            owner, repo, commit_sha or default_branch, access_token, list(by_file.keys())
        )

        file_diffs: List[Dict[str, object]] = []
        change_records: List[Dict[str, object]] = []

        for file_path, file_findings in by_file.items():
            original = sources.get(file_path)
            if original is None:
                continue
            language = language_for_path(file_path)
            fixed, summary, breaking = await self._fix_file(
                file_path, language, original, file_findings
            )
            if fixed is None or fixed.strip() == original.strip():
                continue
            diff_text = make_unified_diff(original, fixed, file_path)
            file_diffs.append(
                {
                    "file_path": file_path,
                    "original": original,
                    "modified": fixed,
                    "diff": diff_text,
                    "breaking_change": breaking,
                    "change_summary": summary,
                }
            )
            change_records.append(
                {
                    "file_path": file_path,
                    "change_summary": summary,
                    "breaking_change": breaking,
                    "categories": sorted({str(f.get("category")) for f in file_findings}),
                }
            )

        stats = summarize_changes(
            [
                {"file_path": d["file_path"], "original": d["original"], "modified": d["modified"]}
                for d in file_diffs
            ]
        )

        title, body = await self._build_pr_text(repo_full_name, change_records, file_diffs)
        return {
            "file_diffs": file_diffs,
            "diff_stats": stats,
            "title": title,
            "body": body,
        }

    async def _fix_file(
        self,
        file_path: str,
        language: str,
        original: str,
        findings: List[Dict[str, object]],
    ) -> tuple[Optional[str], str, bool]:
        if not ai_client.enabled:
            return None, "", False
        sys_prompt, user_prompt = build_refactor_prompt(
            file_path, language, original, findings
        )
        raw = await ai_client.complete_json(sys_prompt, user_prompt, max_tokens=4096)
        parsed = parse_refactor_response(raw)
        if parsed is None:
            return None, "", False
        return (
            parsed["fixed_code"],
            parsed["change_summary"],
            bool(parsed["breaking_change"]),
        )

    async def _load_sources(
        self,
        owner: str,
        repo: str,
        ref: str,
        access_token: Optional[str],
        file_paths: List[str],
    ) -> Dict[str, str]:
        """Fetch the current content of the files being refactored from GitHub."""
        service = GitHubService(access_token=access_token)
        with tempfile.TemporaryDirectory(prefix="auditor-refactor-") as tmp:
            try:
                root = await service.download_repo_tarball(owner, repo, ref, tmp)
            except Exception as exc:
                logger.warning("Failed to download repo for refactor: %s", exc)
                return {}
            sources: Dict[str, str] = {}
            for rel in file_paths:
                abs_path = os.path.join(root, rel)
                if os.path.isfile(abs_path):
                    try:
                        with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
                            sources[rel] = fh.read()
                    except OSError:
                        continue
            return sources

    async def _build_pr_text(
        self,
        repo_full_name: str,
        change_records: List[Dict[str, object]],
        file_diffs: List[Dict[str, object]],
    ) -> tuple[str, str]:
        if ai_client.enabled and change_records:
            sys_prompt, user_prompt = build_pr_description_prompt(
                repo_full_name, change_records
            )
            text = await ai_client.complete_text(sys_prompt, user_prompt, max_tokens=1200)
            if text:
                first_line = text.strip().splitlines()[0]
                title = first_line.lstrip("# ").strip() or "Automated refactoring fixes"
                return title[:120], text.strip()

        # Deterministic fallback.
        files = ", ".join(d["file_path"] for d in file_diffs) or "selected files"
        title = f"refactor: address auditor findings in {len(file_diffs)} file(s)"
        body_lines = [
            "## Summary",
            "Automated refactoring generated by the AI Codebase Auditor.",
            "",
            "## What changed",
        ]
        for record in change_records:
            body_lines.append(
                f"- `{record['file_path']}`: {record['change_summary'] or 'applied fix'}"
            )
        body_lines += [
            "",
            "## Why",
            f"Addresses findings in: {files}.",
            "",
            "## Testing",
            "Run the project's existing test suite and verify the affected modules.",
            "",
            "## Notes",
            (
                "Contains potential breaking changes — review carefully."
                if any(r.get("breaking_change") for r in change_records)
                else "No breaking changes expected."
            ),
        ]
        return title, "\n".join(body_lines)


refactor_service = RefactorService()
