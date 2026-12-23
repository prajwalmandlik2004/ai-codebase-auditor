"""GPT-4o prompt builders. Each module exposes a ``build_prompt`` style function returning a
``(system_prompt, user_prompt)`` tuple (or a single string for free-form generations)."""
from app.ai.prompts.circular_dep_analysis import build_circular_dep_prompt
from app.ai.prompts.dead_code_analysis import build_dead_code_prompt
from app.ai.prompts.pr_description import build_pr_description_prompt
from app.ai.prompts.refactor_generation import build_refactor_prompt
from app.ai.prompts.smell_detection import build_smell_prompt
from app.ai.prompts.vulnerability_scan import build_vulnerability_prompt

__all__ = [
    "build_smell_prompt",
    "build_vulnerability_prompt",
    "build_dead_code_prompt",
    "build_circular_dep_prompt",
    "build_refactor_prompt",
    "build_pr_description_prompt",
]
