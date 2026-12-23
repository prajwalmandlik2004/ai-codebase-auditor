"""Prompt builder for circular dependency analysis."""
from __future__ import annotations

import json
from typing import List, Tuple

_SYSTEM = """You are a software architect. You receive a set of circular import/dependency cycles \
discovered in a codebase's module graph. For EACH cycle, explain why it is problematic and how to \
break it.

For every cycle produce one finding:
- title: short, referencing the files involved
- description: WHY this cycle is harmful (tight coupling, fragile init order, testability, \
import errors) specific to the files
- suggestion: a concrete strategy to break it (extract a shared module, dependency inversion, \
move a symbol, lazy import, etc.)
- severity: "critical" for cycles of length 2-3 among core modules, otherwise "warning"
- category must always be "circular_dep"
- file_path: the first file in the cycle

Return STRICT JSON only:
{
  "findings": [
    {
      "title": "string",
      "description": "string",
      "suggestion": "string",
      "severity": "critical|warning",
      "category": "circular_dep",
      "file_path": "string",
      "confidence": 0.0-1.0
    }
  ]
}"""


def build_circular_dep_prompt(cycles: List[List[str]]) -> Tuple[str, str]:
    user = (
        "The dependency graph analysis found the following import cycles "
        "(each is an ordered list of files that import the next, returning to the first):\n\n"
        f"{json.dumps(cycles, indent=2)}\n\n"
        "Produce one finding per cycle and return the JSON object."
    )
    return _SYSTEM, user
