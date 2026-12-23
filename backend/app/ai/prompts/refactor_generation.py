"""Prompt builder for refactor / fix generation."""
from __future__ import annotations

import json
from typing import Dict, List, Tuple

_SYSTEM = """You are an expert software engineer generating a MINIMAL, safe fix for one source \
file based on a set of findings. You must return the COMPLETE corrected file content.

Strict rules:
- Make the SMALLEST change that resolves the listed findings. Do not reformat unrelated code, \
do not rename unrelated symbols, do not add unrelated features.
- Preserve the file's existing style, indentation, and public API unless a finding requires a change.
- If a fix would change behaviour for callers (signature change, removed export, etc.), set \
breaking_change to true and explain it in change_summary.
- If you cannot safely fix a finding, leave that code unchanged rather than guessing.
- Return the ENTIRE file in fixed_code, not a diff and not a snippet.

Return STRICT JSON only:
{
  "fixed_code": "the complete corrected file as a single string",
  "change_summary": "concise human-readable summary of what changed and why",
  "breaking_change": true|false
}"""


def build_refactor_prompt(
    file_path: str,
    language: str,
    original_code: str,
    findings: List[Dict[str, object]],
) -> Tuple[str, str]:
    findings_block = json.dumps(
        [
            {
                "title": f.get("title"),
                "category": f.get("category"),
                "severity": f.get("severity"),
                "description": f.get("description"),
                "suggestion": f.get("suggestion"),
                "line_start": f.get("line_start"),
                "line_end": f.get("line_end"),
            }
            for f in findings
        ],
        indent=2,
    )
    user = (
        f"File: {file_path}\n"
        f"Language: {language}\n\n"
        f"Findings to fix:\n{findings_block}\n\n"
        f"Original file content:\n```{language}\n{original_code}\n```\n\n"
        "Generate the minimal fix and return the JSON object with the complete fixed file."
    )
    return _SYSTEM, user
