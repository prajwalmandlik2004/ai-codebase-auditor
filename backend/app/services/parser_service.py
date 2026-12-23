"""Walk a repository directory and parse every supported file with tree-sitter."""
from __future__ import annotations

import logging
import os
from typing import Dict, List, Optional

from app.config import settings
from app.parsers import get_parser_for_path, is_supported
from app.parsers.base_parser import ParsedFile

logger = logging.getLogger(__name__)

# Directories we never descend into.
_IGNORED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    ".next",
    "out",
    ".turbo",
    "coverage",
    "vendor",
    ".mypy_cache",
    ".pytest_cache",
    "migrations",
    "__snapshots__",
}


class ParserService:
    """Discovers and parses source files within a repository root."""

    def __init__(self, repo_root: str) -> None:
        self.repo_root = repo_root

    def discover_files(self) -> List[str]:
        """Return repo-relative paths of all supported source files (size-capped)."""
        found: List[str] = []
        for dirpath, dirnames, filenames in os.walk(self.repo_root):
            dirnames[:] = [d for d in dirnames if d not in _IGNORED_DIRS and not d.startswith(".")]
            for filename in filenames:
                abs_path = os.path.join(dirpath, filename)
                if not is_supported(abs_path):
                    continue
                try:
                    if os.path.getsize(abs_path) > settings.max_file_bytes:
                        continue
                except OSError:
                    continue
                rel_path = os.path.relpath(abs_path, self.repo_root)
                found.append(rel_path)
            if len(found) >= settings.max_files_per_audit:
                break
        return sorted(found)[: settings.max_files_per_audit]

    def read_file(self, rel_path: str) -> Optional[str]:
        abs_path = os.path.join(self.repo_root, rel_path)
        try:
            with open(abs_path, "r", encoding="utf-8", errors="replace") as fh:
                return fh.read()
        except OSError as exc:
            logger.warning("Could not read %s: %s", rel_path, exc)
            return None

    def parse_file(self, rel_path: str, source: str) -> Optional[ParsedFile]:
        parser = get_parser_for_path(rel_path)
        if parser is None:
            return None
        return parser.parse(rel_path, source)

    def parse_all(self, rel_paths: List[str]) -> Dict[str, ParsedFile]:
        """Parse a list of files, returning a mapping of path -> ParsedFile."""
        results: Dict[str, ParsedFile] = {}
        for rel_path in rel_paths:
            source = self.read_file(rel_path)
            if source is None:
                continue
            parsed = self.parse_file(rel_path, source)
            if parsed is not None:
                results[rel_path] = parsed
        return results
