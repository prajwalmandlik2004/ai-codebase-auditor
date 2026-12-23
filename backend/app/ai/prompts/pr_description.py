"""Prompt builder for generating a pull request title + body (markdown)."""
from __future__ import annotations

import json
from typing import Dict, List, Tuple

_SYSTEM = """You are a senior engineer writing a professional pull request description for an \
automated refactoring change produced by an AI code auditor.

Write a clear, concise PR with this exact markdown structure:

# <a short imperative PR title on the first line, no markdown prefix needed beyond this heading>

## Summary
A 1-3 sentence overview of what this PR does.

## What changed
- bullet list of the concrete changes per file

## Why
Explain the motivation, referencing the categories of findings addressed.

## Testing
Concrete suggestions for how a reviewer should verify the change.

## Notes
Call out any breaking changes explicitly, or state "No breaking changes expected."

Keep it factual and professional. Do not invent changes that are not in the provided data."""


def build_pr_description_prompt(
    repo_full_name: str,
    changes: List[Dict[str, object]],
) -> Tuple[str, str]:
    """``changes`` is a list of {file_path, change_summary, breaking_change, categories}."""
    user = (
        f"Repository: {repo_full_name}\n\n"
        f"Changes included in this PR:\n{json.dumps(changes, indent=2)}\n\n"
        "Write the PR description in the required markdown structure."
    )
    return _SYSTEM, user
