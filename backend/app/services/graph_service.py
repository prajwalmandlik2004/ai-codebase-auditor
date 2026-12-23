"""Neo4j graph construction and analysis queries.

The graph is scoped per repository (``repo_id``) and tagged per audit (``audit_id``) so that
historical runs do not collide. Nodes:
  (:File {repo_id, audit_id, path, language, loc, ...})
  (:Function {repo_id, audit_id, file, name, line_start, ...})
Relationships:
  (File)-[:IMPORTS]->(File)
  (Function)-[:DEFINED_IN]->(File)
  (Function)-[:CALLS]->(Function)
"""
from __future__ import annotations

import logging
import os
from typing import Dict, List, Optional

from app.neo4j_client import neo4j_client
from app.parsers.base_parser import ParsedFile
from app.parsers.parser_factory import language_for_path

logger = logging.getLogger(__name__)


def _resolve_import_target(
    importer_path: str,
    import_source: str,
    is_relative: bool,
    known_files: Dict[str, str],
) -> Optional[str]:
    """Resolve an import's source string to a known repo-relative file path.

    ``known_files`` maps a normalised module key -> actual file path. We try a sequence of
    candidate keys for both relative and absolute imports.
    """
    candidates: List[str] = []

    if is_relative or import_source.startswith("."):
        base_dir = os.path.dirname(importer_path)
        # Strip leading dots for JS-style ("./x", "../x") and Python-style (".x", "..x").
        rel = import_source
        up = 0
        while rel.startswith("."):
            rel = rel[1:]
            up += 1
        target_dir = base_dir
        for _ in range(max(0, up - 1)):
            target_dir = os.path.dirname(target_dir)
        rel_path = rel.replace(".", "/").strip("/")
        joined = os.path.normpath(os.path.join(target_dir, rel_path)) if rel_path else target_dir
        candidates.append(joined)
    else:
        mod_path = import_source.replace(".", "/")
        candidates.append(mod_path)
        candidates.append(import_source)

    suffixes = ["", ".py", ".js", ".jsx", ".ts", ".tsx", "/index.js", "/index.ts", "/__init__.py"]
    for cand in candidates:
        for suffix in suffixes:
            key = (cand + suffix).lstrip("./")
            if key in known_files:
                return known_files[key]
    return None


class GraphService:
    def __init__(self) -> None:
        self.client = neo4j_client

    async def clear_repo_graph(self, repo_id: str) -> None:
        """Delete all nodes/relationships for a repository before re-analysis."""
        await self.client.run_write(
            "MATCH (n {repo_id: $repo_id}) DETACH DELETE n",
            {"repo_id": repo_id},
        )

    async def build_file_graph(
        self,
        repo_id: str,
        audit_id: str,
        parsed_files: Dict[str, ParsedFile],
        sources: Optional[Dict[str, str]] = None,
        findings_by_file: Optional[Dict[str, int]] = None,
    ) -> None:
        """Create File/Function nodes and IMPORTS/DEFINED_IN/CALLS relationships."""
        findings_by_file = findings_by_file or {}
        sources = sources or {}

        # Index of normalised file keys -> actual path for import resolution.
        known_files: Dict[str, str] = {}
        for path in parsed_files:
            normalised = path.replace("\\", "/")
            known_files[normalised] = path
            stem, _ext = os.path.splitext(normalised)
            known_files[stem] = path

        # 1. Create File nodes.
        file_rows = []
        for path, parsed in parsed_files.items():
            file_rows.append(
                {
                    "path": path,
                    "language": language_for_path(path),
                    "loc": parsed.lines_of_code,
                    "function_count": parsed.function_count,
                    "findings_count": findings_by_file.get(path, 0),
                }
            )
        if file_rows:
            await self.client.run_write(
                """
                UNWIND $rows AS row
                MERGE (f:File {repo_id: $repo_id, audit_id: $audit_id, path: row.path})
                SET f.language = row.language,
                    f.loc = row.loc,
                    f.function_count = row.function_count,
                    f.findings_count = row.findings_count
                """,
                {"rows": file_rows, "repo_id": repo_id, "audit_id": audit_id},
            )

        # 2. Create Function nodes + DEFINED_IN.
        function_rows = []
        for path, parsed in parsed_files.items():
            for fn in parsed.functions:
                function_rows.append(
                    {
                        "file": path,
                        "name": fn.name,
                        "qualified": f"{path}::{fn.parent_class or ''}::{fn.name}",
                        "line_start": fn.line_start,
                        "line_end": fn.line_end,
                    }
                )
        if function_rows:
            await self.client.run_write(
                """
                UNWIND $rows AS row
                MATCH (f:File {repo_id: $repo_id, audit_id: $audit_id, path: row.file})
                MERGE (fn:Function {repo_id: $repo_id, audit_id: $audit_id, qualified: row.qualified})
                SET fn.name = row.name,
                    fn.file = row.file,
                    fn.line_start = row.line_start,
                    fn.line_end = row.line_end
                MERGE (fn)-[:DEFINED_IN]->(f)
                """,
                {"rows": function_rows, "repo_id": repo_id, "audit_id": audit_id},
            )

        # 3. Create IMPORTS edges between files.
        import_rows = []
        for path, parsed in parsed_files.items():
            seen_targets = set()
            for imp in parsed.imports:
                target = _resolve_import_target(
                    path, imp.source, imp.is_relative, known_files
                )
                if target and target != path and target not in seen_targets:
                    seen_targets.add(target)
                    import_rows.append({"source": path, "target": target})
        if import_rows:
            await self.client.run_write(
                """
                UNWIND $rows AS row
                MATCH (a:File {repo_id: $repo_id, audit_id: $audit_id, path: row.source})
                MATCH (b:File {repo_id: $repo_id, audit_id: $audit_id, path: row.target})
                MERGE (a)-[:IMPORTS]->(b)
                """,
                {"rows": import_rows, "repo_id": repo_id, "audit_id": audit_id},
            )

        # 4. Create CALLS edges using a name-occurrence heuristic across the repo.
        call_rows = self._compute_call_edges(parsed_files, sources)
        if call_rows:
            await self.client.run_write(
                """
                UNWIND $rows AS row
                MATCH (caller:Function {repo_id: $repo_id, audit_id: $audit_id, qualified: row.caller})
                MATCH (callee:Function {repo_id: $repo_id, audit_id: $audit_id, qualified: row.callee})
                MERGE (caller)-[:CALLS]->(callee)
                """,
                {"rows": call_rows, "repo_id": repo_id, "audit_id": audit_id},
            )

    @staticmethod
    def _compute_call_edges(
        parsed_files: Dict[str, ParsedFile], sources: Dict[str, str]
    ) -> List[Dict[str, str]]:
        """Heuristic call graph.

        A function ``caller`` is said to CALL ``callee`` when the callee's name appears (as a
        word) inside the caller's body line range. This is approximate but sufficient to surface
        obviously-unreferenced functions for dead-code analysis. Self-references are ignored.
        """
        import re

        # Map callee name -> list of qualified ids (a name may exist in multiple files).
        name_to_qualified: Dict[str, List[str]] = {}
        for path, parsed in parsed_files.items():
            for fn in parsed.functions:
                qualified = f"{path}::{fn.parent_class or ''}::{fn.name}"
                name_to_qualified.setdefault(fn.name, []).append(qualified)

        edges: List[Dict[str, str]] = []
        seen = set()
        for path, parsed in parsed_files.items():
            source = sources.get(path)
            if not source:
                continue
            lines = source.splitlines()
            for fn in parsed.functions:
                caller_qualified = f"{path}::{fn.parent_class or ''}::{fn.name}"
                body = "\n".join(lines[fn.line_start : fn.line_end])
                referenced = set(re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\b", body))
                for name in referenced:
                    if name == fn.name:
                        continue
                    for callee_qualified in name_to_qualified.get(name, []):
                        if callee_qualified == caller_qualified:
                            continue
                        key = (caller_qualified, callee_qualified)
                        if key in seen:
                            continue
                        seen.add(key)
                        edges.append(
                            {"caller": caller_qualified, "callee": callee_qualified}
                        )
        return edges

    async def register_calls(
        self, repo_id: str, audit_id: str, call_pairs: List[Dict[str, str]]
    ) -> None:
        """Persist CALLS edges computed by the analyzer (caller/callee qualified names)."""
        if not call_pairs:
            return
        await self.client.run_write(
            """
            UNWIND $rows AS row
            MATCH (caller:Function {repo_id: $repo_id, audit_id: $audit_id, qualified: row.caller})
            MATCH (callee:Function {repo_id: $repo_id, audit_id: $audit_id, qualified: row.callee})
            MERGE (caller)-[:CALLS]->(callee)
            """,
            {"rows": call_pairs, "repo_id": repo_id, "audit_id": audit_id},
        )

    async def get_full_graph(self, repo_id: str, audit_id: str) -> Dict[str, list]:
        """Return all File nodes and IMPORTS edges as ``{nodes, edges}`` for D3."""
        nodes = await self.client.run(
            """
            MATCH (f:File {repo_id: $repo_id, audit_id: $audit_id})
            OPTIONAL MATCH (other:File {repo_id: $repo_id, audit_id: $audit_id})-[:IMPORTS]->(f)
            WITH f, count(DISTINCT other) AS dependents
            RETURN f.path AS id, f.language AS language, f.loc AS loc,
                   f.findings_count AS findings_count, dependents
            """,
            {"repo_id": repo_id, "audit_id": audit_id},
        )
        edges = await self.client.run(
            """
            MATCH (a:File {repo_id: $repo_id, audit_id: $audit_id})-[:IMPORTS]->(b:File {repo_id: $repo_id, audit_id: $audit_id})
            RETURN a.path AS source, b.path AS target
            """,
            {"repo_id": repo_id, "audit_id": audit_id},
        )
        return {"nodes": nodes, "edges": edges}

    async def find_circular_deps(
        self, repo_id: str, audit_id: str
    ) -> List[List[str]]:
        """Return import cycles (lists of file paths) of length 2..5.

        Variable-length cycle detection is potentially very expensive on densely-connected
        graphs, so the query runs with a server-side transaction timeout and the path
        expansion is capped early. If it times out, the caller treats it as "no cycles" and
        the graph still renders.
        """
        rows = await self.client.run(
            """
            MATCH path=(f:File {repo_id: $repo_id, audit_id: $audit_id})-[:IMPORTS*2..5]->(f)
            WITH nodes(path) AS ns
            LIMIT 200
            RETURN [n IN ns | n.path] AS files
            """,
            {"repo_id": repo_id, "audit_id": audit_id},
            timeout=12.0,
        )
        seen = set()
        cycles: List[List[str]] = []
        for row in rows:
            files = row.get("files", [])
            if len(files) < 3:
                continue
            ring = files[:-1]  # drop the repeated closing node
            key = frozenset(ring)
            if key in seen:
                continue
            seen.add(key)
            cycles.append(ring)
        return cycles

    async def find_dead_functions(
        self, repo_id: str, audit_id: str
    ) -> List[Dict[str, object]]:
        """Functions with no incoming CALLS relationship."""
        rows = await self.client.run(
            """
            MATCH (fn:Function {repo_id: $repo_id, audit_id: $audit_id})
            WHERE NOT ( ()-[:CALLS]->(fn) )
            RETURN fn.file AS file, fn.name AS name,
                   fn.line_start AS line_start, fn.line_end AS line_end
            """,
            {"repo_id": repo_id, "audit_id": audit_id},
        )
        return rows

    async def find_hotspots(
        self, repo_id: str, audit_id: str, limit: int = 20
    ) -> List[Dict[str, object]]:
        """Top files by incoming imports (highest coupling)."""
        rows = await self.client.run(
            """
            MATCH (f:File {repo_id: $repo_id, audit_id: $audit_id})
            OPTIONAL MATCH (incoming:File {repo_id: $repo_id, audit_id: $audit_id})-[:IMPORTS]->(f)
            OPTIONAL MATCH (f)-[:IMPORTS]->(outgoing:File {repo_id: $repo_id, audit_id: $audit_id})
            WITH f, count(DISTINCT incoming) AS in_count, count(DISTINCT outgoing) AS out_count
            RETURN f.path AS file_path, in_count AS incoming_imports,
                   out_count AS outgoing_imports, f.findings_count AS findings_count
            ORDER BY in_count DESC
            LIMIT $limit
            """,
            {"repo_id": repo_id, "audit_id": audit_id, "limit": limit},
        )
        return rows


graph_service = GraphService()
