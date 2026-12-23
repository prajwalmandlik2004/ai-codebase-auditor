"""Route a file extension to the appropriate parser instance."""
from __future__ import annotations

import os
from typing import Dict, Optional

from app.parsers.base_parser import BaseParser
from app.parsers.javascript_parser import JavaScriptParser
from app.parsers.python_parser import PythonParser

# Lazily-built singleton parser instances keyed by language.
_PARSER_CACHE: Dict[str, BaseParser] = {}

_EXTENSION_LANGUAGE = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "tsx",
}

SUPPORTED_EXTENSIONS = set(_EXTENSION_LANGUAGE.keys())


def _build_parser(language: str) -> BaseParser:
    if language == "python":
        return PythonParser()
    return JavaScriptParser(language=language)


def is_supported(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in SUPPORTED_EXTENSIONS


def get_parser_for_path(path: str) -> Optional[BaseParser]:
    """Return a cached parser for the file's extension, or ``None`` if unsupported."""
    ext = os.path.splitext(path)[1].lower()
    language = _EXTENSION_LANGUAGE.get(ext)
    if language is None:
        return None
    if language not in _PARSER_CACHE:
        _PARSER_CACHE[language] = _build_parser(language)
    return _PARSER_CACHE[language]


def language_for_path(path: str) -> str:
    """Return a human/graph-friendly language label for a path."""
    ext = os.path.splitext(path)[1].lower()
    lang = _EXTENSION_LANGUAGE.get(ext)
    if lang in ("typescript", "tsx"):
        return "typescript"
    if lang == "javascript":
        return "javascript"
    if lang == "python":
        return "python"
    if ext in (".json", ".yml", ".yaml", ".toml", ".ini", ".cfg"):
        return "config"
    return "other"
