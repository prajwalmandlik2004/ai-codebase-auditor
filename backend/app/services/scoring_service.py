"""Aggregate file-level and overall health scores, and compute trends."""
from __future__ import annotations

from typing import Dict, List

from app.parsers.base_parser import ParsedFile

# Severity weights used to penalise the overall score.
_SEVERITY_WEIGHT = {"critical": 8.0, "warning": 3.0, "info": 1.0}


class ScoringService:
    def compute_file_score(
        self,
        parsed: ParsedFile,
        finding_count: int,
        critical_count: int,
    ) -> Dict[str, float]:
        """Compute complexity (0-100, higher = more complex) and maintainability scores."""
        loc = parsed.lines_of_code
        fn_count = parsed.function_count

        avg_fn_len = (loc / fn_count) if fn_count else loc
        long_fns = sum(
            1 for fn in parsed.functions if (fn.line_end - fn.line_start + 1) > 50
        )
        big_params = sum(1 for fn in parsed.functions if len(fn.parameters) > 5)

        complexity = (
            min(loc / 5.0, 50)
            + min(avg_fn_len, 30)
            + long_fns * 4
            + big_params * 3
            + parsed.dependency_count * 1.5
        )
        complexity = round(min(complexity, 100.0), 2)

        maintainability = 100.0
        maintainability -= complexity * 0.4
        maintainability -= finding_count * 3.0
        maintainability -= critical_count * 6.0
        maintainability = round(max(0.0, min(100.0, maintainability)), 2)

        return {
            "complexity_score": complexity,
            "maintainability_score": maintainability,
            "lines_of_code": loc,
            "function_count": fn_count,
            "dependency_count": parsed.dependency_count,
        }

    def compute_overall_score(
        self,
        total_files: int,
        findings: List[Dict[str, object]],
        file_scores: List[Dict[str, float]],
    ) -> int:
        """Compute an overall 0-100 health score for an audit run."""
        if total_files == 0:
            return 100

        penalty = 0.0
        for finding in findings:
            severity = str(finding.get("severity", "info"))
            penalty += _SEVERITY_WEIGHT.get(severity, 1.0)
        # Normalise penalty by repo size so small and large repos are comparable.
        normalised_penalty = penalty / max(total_files, 1)

        avg_maintainability = (
            sum(fs["maintainability_score"] for fs in file_scores) / len(file_scores)
            if file_scores
            else 100.0
        )

        score = 0.6 * avg_maintainability + 0.4 * (100.0 - min(normalised_penalty * 10, 100))
        return int(max(0, min(100, round(score))))

    def build_summary(
        self,
        findings: List[Dict[str, object]],
        overall_score: int,
        total_files: int,
    ) -> Dict[str, object]:
        """Build the JSON summary persisted on the audit run."""
        severity_counts = {"critical": 0, "warning": 0, "info": 0}
        category_counts = {
            "smell": 0,
            "vulnerability": 0,
            "dead_code": 0,
            "circular_dep": 0,
            "complexity": 0,
        }
        for finding in findings:
            sev = str(finding.get("severity", "info"))
            cat = str(finding.get("category", "smell"))
            if sev in severity_counts:
                severity_counts[sev] += 1
            if cat in category_counts:
                category_counts[cat] += 1

        return {
            "overall_score": overall_score,
            "total_files": total_files,
            "total_findings": len(findings),
            "severity_counts": severity_counts,
            "category_counts": category_counts,
        }

    def trend_direction(self, scores: List[int]) -> Dict[str, object]:
        """Given an ordered (oldest -> newest) list of scores, return direction + delta."""
        if len(scores) < 2:
            return {"trend_direction": "flat", "delta": 0}
        delta = scores[-1] - scores[0]
        if delta > 2:
            direction = "up"
        elif delta < -2:
            direction = "down"
        else:
            direction = "flat"
        return {"trend_direction": direction, "delta": delta}


scoring_service = ScoringService()
