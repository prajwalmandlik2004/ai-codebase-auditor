"""Unified diff generation and parsing helpers."""
from __future__ import annotations

import difflib
from typing import Dict, List


def make_unified_diff(
    original: str,
    modified: str,
    file_path: str,
) -> str:
    """Return a unified diff between two file contents."""
    original_lines = original.splitlines(keepends=True)
    modified_lines = modified.splitlines(keepends=True)
    if original_lines and not original_lines[-1].endswith("\n"):
        original_lines[-1] += "\n"
    if modified_lines and not modified_lines[-1].endswith("\n"):
        modified_lines[-1] += "\n"
    diff = difflib.unified_diff(
        original_lines,
        modified_lines,
        fromfile=f"a/{file_path}",
        tofile=f"b/{file_path}",
        lineterm="\n",
    )
    return "".join(diff)


def diff_stats(original: str, modified: str) -> Dict[str, int]:
    """Compute additions/deletions counts between two contents."""
    additions = 0
    deletions = 0
    diff = difflib.unified_diff(
        original.splitlines(),
        modified.splitlines(),
        lineterm="",
    )
    for line in diff:
        if line.startswith("+") and not line.startswith("+++"):
            additions += 1
        elif line.startswith("-") and not line.startswith("---"):
            deletions += 1
    return {"additions": additions, "deletions": deletions}


def summarize_changes(diffs: List[Dict[str, str]]) -> Dict[str, int]:
    """Aggregate diff stats across multiple files.

    ``diffs`` is a list of ``{"file_path", "original", "modified"}`` dicts.
    """
    total_add = 0
    total_del = 0
    for entry in diffs:
        stats = diff_stats(entry.get("original", ""), entry.get("modified", ""))
        total_add += stats["additions"]
        total_del += stats["deletions"]
    return {
        "files_changed": len(diffs),
        "additions": total_add,
        "deletions": total_del,
    }
