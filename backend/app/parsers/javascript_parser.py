"""JavaScript / TypeScript source parser built on tree-sitter."""
from __future__ import annotations

import logging
from typing import List, Optional

import tree_sitter_javascript as tsjavascript
import tree_sitter_typescript as tstypescript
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

_JS_LANGUAGE = Language(tsjavascript.language())
_TS_LANGUAGE = Language(tstypescript.language_typescript())
_TSX_LANGUAGE = Language(tstypescript.language_tsx())


class JavaScriptParser(BaseParser):
    """Handles .js, .jsx, .ts, .tsx via the matching tree-sitter grammar."""

    def __init__(self, language: str = "javascript") -> None:
        self.language = language
        if language == "typescript":
            self._parser = Parser(_TS_LANGUAGE)
        elif language == "tsx":
            self._parser = Parser(_TSX_LANGUAGE)
        else:
            self._parser = Parser(_JS_LANGUAGE)

    def parse(self, file_path: str, source: str) -> ParsedFile:
        result = ParsedFile(
            file_path=file_path,
            language=self.language,
            lines_of_code=self.count_loc(source),
        )
        try:
            source_bytes = source.encode("utf-8")
            tree = self._parser.parse(source_bytes)
            self._walk(tree.root_node, source_bytes, result)
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("JS/TS parse failed for %s: %s", file_path, exc)
            result.parse_error = str(exc)
        return result

    def _text(self, node: Optional[Node], source: bytes) -> str:
        if node is None:
            return ""
        return source[node.start_byte : node.end_byte].decode("utf-8", errors="replace")

    def _walk(self, node: Node, source: bytes, result: ParsedFile) -> None:
        for child in node.children:
            ntype = child.type
            if ntype == "import_statement":
                self._handle_import(child, source, result)
            elif ntype in ("function_declaration", "generator_function_declaration"):
                self._handle_function(child, source, result, parent_class=None)
            elif ntype == "class_declaration":
                self._handle_class(child, source, result)
            elif ntype == "export_statement":
                self._handle_export(child, source, result)
            elif ntype in ("lexical_declaration", "variable_declaration"):
                self._handle_variable(child, source, result)
            elif ntype in (
                "expression_statement",
                "if_statement",
                "for_statement",
                "while_statement",
                "try_statement",
            ):
                self._walk(child, source, result)

    def _handle_import(self, node: Node, source: bytes, result: ParsedFile) -> None:
        source_node = node.child_by_field_name("source")
        source_mod = self._text(source_node, source).strip("'\"`")
        is_relative = source_mod.startswith(".") or source_mod.startswith("/")
        named: List[str] = []
        for descendant in self._iter(node):
            if descendant.type in ("identifier", "import_specifier"):
                text = self._text(descendant, source)
                if text and text not in ("import", "from"):
                    named.append(text.split(" as ")[0].strip())
        if named:
            for name in named:
                result.imports.append(
                    ImportInfo(name=name, source=source_mod, is_relative=is_relative)
                )
        elif source_mod:
            result.imports.append(
                ImportInfo(name=source_mod, source=source_mod, is_relative=is_relative)
            )

    def _iter(self, node: Node):
        for child in node.children:
            yield child
            yield from self._iter(child)

    def _handle_function(
        self,
        node: Node,
        source: bytes,
        result: ParsedFile,
        parent_class: Optional[str],
    ) -> None:
        name_node = node.child_by_field_name("name")
        name = self._text(name_node, source) or "anonymous"
        params = self._extract_params(node, source)
        return_node = node.child_by_field_name("return_type")
        return_type = self._text(return_node, source).lstrip(": ") if return_node else None
        result.functions.append(
            FunctionInfo(
                name=name,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                parameters=params,
                return_type=return_type or None,
                is_method=parent_class is not None,
                parent_class=parent_class,
            )
        )

    def _extract_params(self, node: Node, source: bytes) -> List[str]:
        params: List[str] = []
        params_node = node.child_by_field_name("parameters")
        if params_node is None:
            return params
        for child in params_node.children:
            if child.type in (
                "identifier",
                "required_parameter",
                "optional_parameter",
                "rest_pattern",
            ):
                text = self._text(child, source).split(":")[0].split("=")[0].strip()
                text = text.lstrip(".").strip()
                if text and text not in ("(", ")", ","):
                    params.append(text)
        return params

    def _handle_class(self, node: Node, source: bytes, result: ParsedFile) -> None:
        name_node = node.child_by_field_name("name")
        name = self._text(name_node, source) or "AnonymousClass"
        bases: List[str] = []
        heritage = node.child_by_field_name("superclass") or self._find_heritage(node)
        if heritage is not None:
            text = self._text(heritage, source).replace("extends", "").strip()
            if text:
                bases.append(text.split()[0])
        methods: List[str] = []
        body = node.child_by_field_name("body")
        if body is not None:
            for child in body.children:
                if child.type in ("method_definition",):
                    method_name_node = child.child_by_field_name("name")
                    method_name = self._text(method_name_node, source)
                    methods.append(method_name)
                    params = self._extract_params(child, source)
                    result.functions.append(
                        FunctionInfo(
                            name=method_name,
                            line_start=child.start_point[0] + 1,
                            line_end=child.end_point[0] + 1,
                            parameters=params,
                            is_method=True,
                            parent_class=name,
                        )
                    )
        result.classes.append(
            ClassInfo(
                name=name,
                line_start=node.start_point[0] + 1,
                line_end=node.end_point[0] + 1,
                methods=methods,
                parent_classes=bases,
            )
        )

    def _find_heritage(self, node: Node) -> Optional[Node]:
        for child in node.children:
            if child.type == "class_heritage":
                return child
        return None

    def _handle_export(self, node: Node, source: bytes, result: ParsedFile) -> None:
        for child in node.children:
            if child.type == "function_declaration":
                self._handle_function(child, source, result, parent_class=None)
                name_node = child.child_by_field_name("name")
                if name_node is not None:
                    result.exports.append(self._text(name_node, source))
            elif child.type == "class_declaration":
                self._handle_class(child, source, result)
                name_node = child.child_by_field_name("name")
                if name_node is not None:
                    result.exports.append(self._text(name_node, source))
            elif child.type in ("lexical_declaration", "variable_declaration"):
                self._handle_variable(child, source, result)
                for var in result.variables[-3:]:
                    if var.name not in result.exports:
                        result.exports.append(var.name)
            elif child.type == "identifier":
                result.exports.append(self._text(child, source))

    def _handle_variable(self, node: Node, source: bytes, result: ParsedFile) -> None:
        for child in node.children:
            if child.type == "variable_declarator":
                name_node = child.child_by_field_name("name")
                type_node = child.child_by_field_name("type")
                value_node = child.child_by_field_name("value")
                name = self._text(name_node, source)
                if not name:
                    continue
                result.variables.append(
                    VariableInfo(
                        name=name,
                        line=child.start_point[0] + 1,
                        type_annotation=self._text(type_node, source).lstrip(": ") or None,
                    )
                )
                # Arrow functions and function expressions assigned to a const count as functions.
                if value_node is not None and value_node.type in (
                    "arrow_function",
                    "function_expression",
                ):
                    params = self._extract_params(value_node, source)
                    result.functions.append(
                        FunctionInfo(
                            name=name,
                            line_start=node.start_point[0] + 1,
                            line_end=value_node.end_point[0] + 1,
                            parameters=params,
                        )
                    )
