"""Python source parser built on tree-sitter."""
from __future__ import annotations

import logging
from typing import List, Optional

import tree_sitter_python as tspython
from tree_sitter import Language, Node, Parser

from app.parsers.base_parser import (
    BaseParser,
    ClassInfo,
    FunctionInfo,
    ImportInfo,
    ParsedFile,
    VariableInfo,
)

logger = logging.getLogger(__name__)

_PY_LANGUAGE = Language(tspython.language())


class PythonParser(BaseParser):
    language = "python"

    def __init__(self) -> None:
        self._parser = Parser(_PY_LANGUAGE)

    def parse(self, file_path: str, source: str) -> ParsedFile:
        result = ParsedFile(
            file_path=file_path,
            language=self.language,
            lines_of_code=self.count_loc(source),
        )
        try:
            source_bytes = source.encode("utf-8")
            tree = self._parser.parse(source_bytes)
            self._walk(tree.root_node, source_bytes, result, parent_class=None)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("Python parse failed for %s: %s", file_path, exc)
            result.parse_error = str(exc)
        return result

    def _text(self, node: Optional[Node], source: bytes) -> str:
        if node is None:
            return ""
        return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def _walk(
        self,
        node: Node,
        source: bytes,
        result: ParsedFile,
        parent_class: Optional[str],
    ) -> None:
        for child in node.children:
            if child.type == "import_statement":
                self._handle_import(child, source, result, from_import=False)
            elif child.type == "import_from_statement":
                self._handle_import(child, source, result, from_import=True)
            elif child.type == "function_definition":
                self._handle_function(child, source, result, parent_class)
            elif child.type == "class_definition":
                self._handle_class(child, source, result)
                # Class body is handled inside _handle_class; do not descend again here.
                continue
            elif child.type == "expression_statement" and parent_class is None:
                self._handle_module_assignment(child, source, result)
            # Recurse into compound statements that can nest defs (if/try/with at module level).
            if child.type in (
                "if_statement",
                "try_statement",
                "with_statement",
                "for_statement",
                "while_statement",
            ):
                self._walk(child, source, result, parent_class)

    def _handle_import(
        self, node: Node, source: bytes, result: ParsedFile, from_import: bool
    ) -> None:
        if from_import:
            module_node = node.child_by_field_name("module_name")
            source_mod = self._text(module_node, source)
            is_relative = source_mod.startswith(".") or node.children[1].type == "."
            for child in node.children:
                if child.type in ("dotted_name", "aliased_import", "identifier") and child != module_node:
                    name = self._text(child, source)
                    if name and name not in ("from", "import"):
                        result.imports.append(
                            ImportInfo(name=name, source=source_mod, is_relative=is_relative)
                        )
            if not any(i.source == source_mod for i in result.imports) and source_mod:
                result.imports.append(
                    ImportInfo(name=source_mod, source=source_mod, is_relative=is_relative)
                )
        else:
            for child in node.children:
                if child.type in ("dotted_name", "aliased_import"):
                    name = self._text(child, source)
                    result.imports.append(
                        ImportInfo(name=name, source=name, is_relative=False)
                    )

    def _handle_function(
        self,
        node: Node,
        source: bytes,
        result: ParsedFile,
        parent_class: Optional[str],
    ) -> None:
        name_node = node.child_by_field_name("name")
        name = self._text(name_node, source)
        params = self._extract_params(node, source)
        return_node = node.child_by_field_name("return_type")
        return_type = self._text(return_node, source) if return_node else None
        fn = FunctionInfo(
            name=name,
            line_start=node.start_point[0] + 1,
            line_end=node.end_point[0] + 1,
            parameters=params,
            return_type=return_type,
            is_method=parent_class is not None,
            parent_class=parent_class,
        )
        result.functions.append(fn)

    def _extract_params(self, node: Node, source: bytes) -> List[str]:
        params: List[str] = []
        params_node = node.child_by_field_name("parameters")
        if params_node is None:
            return params
        for child in params_node.children:
            if child.type in (
                "identifier",
                "typed_parameter",
                "default_parameter",
                "typed_default_parameter",
                "list_splat_pattern",
                "dictionary_splat_pattern",
            ):
                text = self._text(child, source).split(":")[0].split("=")[0].strip()
                if text and text not in ("self", "cls", "(", ")", ","):
                    params.append(text)
        return params

    def _handle_class(self, node: Node, source: bytes, result: ParsedFile) -> None:
        name_node = node.child_by_field_name("name")
        name = self._text(name_node, source)
        bases: List[str] = []
        superclasses = node.child_by_field_name("superclasses")
        if superclasses is not None:
            for child in superclasses.children:
                if child.type in ("identifier", "attribute"):
                    bases.append(self._text(child, source))
        methods: List[str] = []
        body = node.child_by_field_name("body")
        if body is not None:
            for child in body.children:
                if child.type == "function_definition":
                    method_name_node = child.child_by_field_name("name")
                    methods.append(self._text(method_name_node, source))
                    self._handle_function(child, source, result, parent_class=name)
        result.classes.append(
            ClassInfo(
                name=name,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                methods=methods,
                parent_classes=bases,
            )
        )

    def _handle_module_assignment(
        self, node: Node, source: bytes, result: ParsedFile
    ) -> None:
        for child in node.children:
            if child.type == "assignment":
                left = child.child_by_field_name("left")
                type_node = child.child_by_field_name("type")
                if left is not None and left.type == "identifier":
                    result.variables.append(
                        VariableInfo(
                            name=self._text(left, source),
                            line=child.start_point[0] + 1,
                            type_annotation=self._text(type_node, source) if type_node else None,
                        )
                    )
