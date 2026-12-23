"""Parse and validate GPT JSON responses defensively."""
from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_VALID_SEVERITIES = {"critical", "warning", "info"}
_VALID_CATEGORIES = {"smell", "vulnerability", "dead_code", "circular_dep", "complexity"}


def _extract_json_object(raw: str) -> Optional[str]:
    """Best-effort extraction of a JSON object from a model response."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```[a-zA-Z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
    start = raw.find("{")
    end = raw.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None
    return raw[start : end + 1]


def parse_findings_response(
    raw: Optional[str],
    default_category: str,
) -> List[Dict[str, Any]]:
    """Parse a findings JSON response into a normalised list of finding dicts.

    Always returns a list — on any parse failure it logs and returns an empty list so the
    pipeline never crashes on a malformed model response.
    """
    if not raw:
        return []
    candidate = _extract_json_object(raw)
    if candidate is None:
        logger.warning("No JSON object found in model response.")
        return []
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        logger.warning("Failed to decode model JSON: %s", exc)
        return []

    raw_findings = data.get("findings")
    if not isinstance(raw_findings, list):
        return []

    normalised: List[Dict[str, Any]] = []
    for item in raw_findings:
        if not isinstance(item, dict):
            continue
        finding = _normalise_finding(item, default_category)
        if finding is not None:
            normalised.append(finding)
    return normalised


def _coerce_int(value: Any) -> Optional[int]:
    try:
        if value is None:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def _normalise_finding(item: Dict[str, Any], default_category: str) -> Optional[Dict[str, Any]]:
    title = str(item.get("title", "")).strip()
    description = str(item.get("description", "")).strip()
    if not title or not description:
        return None

    severity = str(item.get("severity", "info")).strip().lower()
    if severity not in _VALID_SEVERITIES:
        severity = "info"

    category = str(item.get("category", default_category)).strip().lower()
    if category not in _VALID_CATEGORIES:
        category = default_category

    confidence = item.get("confidence", 0.8)
    try:
        confidence = float(confidence)
        if confidence > 1:
            confidence = confidence / 100.0
        confidence = max(0.0, min(1.0, confidence))
    except (TypeError, ValueError):
        confidence = 0.8

    return {
        "title": title[:500],
        "description": description,
        "suggestion": str(item.get("suggestion", "")).strip() or None,
        "severity": severity,
        "category": category,
        "line_start": _coerce_int(item.get("line_start")),
        "line_end": _coerce_int(item.get("line_end")),
        "cwe_id": (str(item.get("cwe_id")).strip() or None) if item.get("cwe_id") else None,
        "code_snippet": str(item.get("code_snippet", "")).strip() or None,
        "confidence": confidence,
    }


def parse_refactor_response(raw: Optional[str]) -> Optional[Dict[str, Any]]:
    """Parse a refactor-generation response. Returns ``None`` on failure."""
    if not raw:
        return None
    candidate = _extract_json_object(raw)
    if candidate is None:
        return None
    try:
        data = json.loads(candidate)
    except json.JSONDecodeError as exc:
        logger.warning("Failed to decode refactor JSON: %s", exc)
        return None
    if "fixed_code" not in data:
        return None
    return {
        "fixed_code": str(data.get("fixed_code", "")),
        "change_summary": str(data.get("change_summary", "")).strip(),
        "breaking_change": bool(data.get("breaking_change", False)),
    }
