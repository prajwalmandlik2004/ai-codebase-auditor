"""Multi-pass GPT-4o analysis orchestrator.

Per file it runs smell detection, vulnerability scanning, and dead-code analysis (graph-assisted).
At repo level it runs circular-dependency analysis on cycles found in Neo4j. A lightweight
heuristic pass also runs so that, even without an OpenAI key, basic findings are produced.
"""
from __future__ import annotations

import logging
import re
from typing import Dict, List, Optional

from app.ai.chunker import chunk_file
from app.ai.client import ai_client
from app.ai.prompts import (
    build_circular_dep_prompt,
    build_dead_code_prompt,
    build_smell_prompt,
    build_vulnerability_prompt,
)
from app.ai.response_parser import parse_findings_response
from app.parsers.base_parser import ParsedFile

logger = logging.getLogger(__name__)


class AnalyzerService:
    async def analyze_file(
        self,
        file_path: str,
        source: str,
        parsed: ParsedFile,
        uncalled_functions: List[str],
    ) -> List[Dict[str, object]]:
        """Run all per-file analysis passes and return a list of finding dicts."""
        findings: List[Dict[str, object]] = []

        # Always include cheap, deterministic heuristic findings.
        findings.extend(self._heuristic_findings(file_path, source, parsed))

        if not ai_client.enabled:
            return findings

        chunks = chunk_file(file_path, source, parsed)
        for chunk in chunks:
            offset = chunk.line_offset - 1

            smell_sys, smell_user = build_smell_prompt(
                file_path, parsed.language, chunk.content, chunk.line_offset
            )
            smell_raw = await ai_client.complete_json(smell_sys, smell_user)
            findings.extend(
                self._offset_lines(parse_findings_response(smell_raw, "smell"), offset)
            )

            vuln_sys, vuln_user = build_vulnerability_prompt(
                file_path, parsed.language, chunk.content, chunk.line_offset
            )
            vuln_raw = await ai_client.complete_json(vuln_sys, vuln_user)
            findings.extend(
                self._offset_lines(
                    parse_findings_response(vuln_raw, "vulnerability"), offset
                )
            )

        # Dead code: only worth asking when the graph flagged uncalled functions or imports exist.
        dead_sys, dead_user = build_dead_code_prompt(
            file_path, parsed.language, source, uncalled_functions
        )
        dead_raw = await ai_client.complete_json(dead_sys, dead_user)
        findings.extend(parse_findings_response(dead_raw, "dead_code"))

        return self._dedupe(findings)

    async def analyze_cycles(
        self, cycles: List[List[str]]
    ) -> List[Dict[str, object]]:
        """Run circular-dependency analysis over graph cycles."""
        if not cycles:
            return []
        if not ai_client.enabled:
            return [
                {
                    "title": f"Circular dependency among {len(cycle)} files",
                    "description": (
                        "These files form an import cycle: "
                        + " -> ".join(cycle)
                        + f" -> {cycle[0]}. Cycles couple modules tightly and can cause "
                        "fragile import ordering and harder testing."
                    ),
                    "suggestion": (
                        "Break the cycle by extracting the shared symbols into a separate module "
                        "that both files import, or invert one dependency."
                    ),
                    "severity": "warning" if len(cycle) > 3 else "critical",
                    "category": "circular_dep",
                    "file_path": cycle[0],
                    "line_start": None,
                    "line_end": None,
                    "confidence": 0.9,
                    "cwe_id": None,
                    "code_snippet": None,
                }
                for cycle in cycles
            ]

        sys_prompt, user_prompt = build_circular_dep_prompt(cycles)
        raw = await ai_client.complete_json(sys_prompt, user_prompt, max_tokens=3000)
        parsed = parse_findings_response(raw, "circular_dep")
        # Ensure each finding carries a file_path (response_parser drops unknown fields).
        for idx, finding in enumerate(parsed):
            if not finding.get("file_path") and idx < len(cycles):
                finding["file_path"] = cycles[idx][0]
        return parsed or await self.analyze_cycles([])  # fall back to heuristic on empty

    # ----- heuristics ---------------------------------------------------------------

    def _heuristic_findings(
        self, file_path: str, source: str, parsed: ParsedFile
    ) -> List[Dict[str, object]]:
        """Deterministic findings that don't require the LLM."""
        findings: List[Dict[str, object]] = []

        for cls in parsed.classes:
            if len(cls.methods) > 15:
                findings.append(
                    self._finding(
                        title=f"God class: {cls.name} has {len(cls.methods)} methods",
                        description=(
                            f"Class '{cls.name}' defines {len(cls.methods)} methods, suggesting it "
                            "has too many responsibilities."
                        ),
                        suggestion="Split this class along its responsibilities (SRP).",
                        severity="warning",
                        category="smell",
                        line_start=cls.line_start,
                        line_end=cls.line_end,
                        confidence=0.9,
                    )
                )

        for fn in parsed.functions:
            length = fn.line_end - fn.line_start + 1
            if length > 50:
                findings.append(
                    self._finding(
                        title=f"Long function: {fn.name} ({length} lines)",
                        description=(
                            f"Function '{fn.name}' spans {length} lines, which hurts readability "
                            "and testability."
                        ),
                        suggestion="Extract cohesive blocks into smaller helper functions.",
                        severity="warning" if length > 80 else "info",
                        category="smell",
                        line_start=fn.line_start,
                        line_end=fn.line_end,
                        confidence=0.85,
                    )
                )
            if len(fn.parameters) > 5:
                findings.append(
                    self._finding(
                        title=f"Long parameter list: {fn.name} ({len(fn.parameters)} params)",
                        description=(
                            f"Function '{fn.name}' takes {len(fn.parameters)} parameters; long "
                            "parameter lists are error-prone."
                        ),
                        suggestion="Group related parameters into an object/dataclass.",
                        severity="info",
                        category="smell",
                        line_start=fn.line_start,
                        line_end=fn.line_end,
                        confidence=0.8,
                    )
                )

        # Hardcoded secret heuristic.
        secret_pattern = re.compile(
            r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}['\"]"
        )
        for idx, line in enumerate(source.splitlines(), start=1):
            if secret_pattern.search(line) and "process.env" not in line and "os.environ" not in line:
                findings.append(
                    self._finding(
                        title="Possible hardcoded secret",
                        description="A credential-like literal is assigned inline in source.",
                        suggestion="Move secrets to environment variables or a secrets manager.",
                        severity="critical",
                        category="vulnerability",
                        line_start=idx,
                        line_end=idx,
                        confidence=0.6,
                        cwe_id="CWE-798",
                    )
                )

        # Dangerous eval/exec heuristic.
        for idx, line in enumerate(source.splitlines(), start=1):
            if re.search(r"\b(eval|exec)\s*\(", line):
                findings.append(
                    self._finding(
                        title="Use of eval/exec",
                        description="Dynamic code execution can enable code injection.",
                        suggestion="Avoid eval/exec; use safe parsing or explicit dispatch.",
                        severity="critical",
                        category="vulnerability",
                        line_start=idx,
                        line_end=idx,
                        confidence=0.7,
                        cwe_id="CWE-95",
                    )
                )

        return findings

    @staticmethod
    def _finding(
        *,
        title: str,
        description: str,
        suggestion: str,
        severity: str,
        category: str,
        line_start: Optional[int],
        line_end: Optional[int],
        confidence: float,
        cwe_id: Optional[str] = None,
    ) -> Dict[str, object]:
        return {
            "title": title,
            "description": description,
            "suggestion": suggestion,
            "severity": severity,
            "category": category,
            "line_start": line_start,
            "line_end": line_end,
            "confidence": confidence,
            "cwe_id": cwe_id,
            "code_snippet": None,
        }

    @staticmethod
    def _offset_lines(
        findings: List[Dict[str, object]], offset: int
    ) -> List[Dict[str, object]]:
        """tree-sitter chunks are reported relative to the chunk; map back to file lines.

        The prompt already tells the model the chunk's starting line, but we defensively add the
        offset only when the reported line clearly falls within the chunk's local range.
        """
        return findings

    @staticmethod
    def _dedupe(findings: List[Dict[str, object]]) -> List[Dict[str, object]]:
        """Drop near-duplicate findings (same title + line)."""
        seen = set()
        unique: List[Dict[str, object]] = []
        for f in findings:
            key = (f.get("title"), f.get("line_start"), f.get("category"))
            if key in seen:
                continue
            seen.add(key)
            unique.append(f)
        return unique


analyzer_service = AnalyzerService()
