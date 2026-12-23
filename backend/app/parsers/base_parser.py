"""Abstract base parser and the shared parsed-file data structures."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class FunctionInfo:
    name: str
    line_start: int
    line_end: int
    parameters: List[str] = field(default_factory=list)
    return_type: Optional[str] = None
    is_method: bool = False
    parent_class: Optional[str] = None


@dataclass
class ClassInfo:
    name: str
    line_start: int
    line_end: int
    methods: List[str] = field(default_factory=list)
    parent_classes: List[str] = field(default_factory=list)


@dataclass
class ImportInfo:
    # The symbol/module imported, e.g. "os" or "Button"
    name: str
    # The module path it came from, e.g. "react" or "./utils"
    source: str
    is_relative: bool = False


@dataclass
class VariableInfo:
    name: str
    line: int
    type_annotation: Optional[str] = None


@dataclass
class ParsedFile:
    """Structured extraction result for a single source file."""

    file_path: str
    language: str
    lines_of_code: int = 0
    functions: List[FunctionInfo] = field(default_factory=list)
    classes: List[ClassInfo] = field(default_factory=list)
    imports: List[ImportInfo] = field(default_factory=list)
    exports: List[str] = field(default_factory=list)
    variables: List[VariableInfo] = field(default_factory=list)
    parse_error: Optional[str] = None

    @property
    def function_count(self) -> int:
        return len(self.functions)

    @property
    def dependency_count(self) -> int:
        return len(self.imports)


class BaseParser(ABC):
    """Interface that every language parser implements."""

    language: str = "unknown"

    @abstractmethod
    def parse(self, file_path: str, source: str) -> ParsedFile:
        """Parse source text into a :class:`ParsedFile`."""
        raise NotImplementedError

    @staticmethod
    def count_loc(source: str) -> int:
        """Count non-empty, non-trivial lines of code."""
        return sum(1 for line in source.splitlines() if line.strip())
