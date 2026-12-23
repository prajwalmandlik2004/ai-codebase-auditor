"""Smart file chunking at AST boundaries to keep GPT requests within token limits."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

from app.parsers.base_parser import ParsedFile

# Rough heuristic: ~4 characters per token. We target a generous per-chunk budget so that a
# single file usually fits in one chunk, splitting only large files at function boundaries.
_CHARS_PER_TOKEN = 4
_TARGET_TOKENS = 2800
_MAX_CHUNK_CHARS = _TARGET_TOKENS * _CHARS_PER_TOKEN


@dataclass
class CodeChunk:
    file_path: str
    language: str
    content: str
    line_offset: int  # 1-based line number where this chunk begins in the original file
    chunk_index: int
    total_chunks: int


def chunk_file(file_path: str, source: str, parsed: ParsedFile) -> List[CodeChunk]:
    """Split a source file into one or more chunks aligned to function boundaries.

    Small files return a single chunk. Large files are split so each chunk ends at a function
    boundary where possible, preserving the original line numbering via ``line_offset``.
    """
    if len(source) <= _MAX_CHUNK_CHARS:
        return [
            CodeChunk(
                file_path=file_path,
                language=parsed.language,
                content=source,
                line_offset=1,
                chunk_index=0,
                total_chunks=1,
            )
        ]

    lines = source.splitlines(keepends=True)
    # Candidate split points: line_start of each top-level function/class (1-based).
    boundaries = sorted(
        {fn.line_start for fn in parsed.functions if not fn.is_method}
        | {cls.line_start for cls in parsed.classes}
    )

    chunks: List[CodeChunk] = []
    start_line = 1  # 1-based inclusive
    current_chars = 0
    buffer: List[str] = []
    buffer_start = 1

    for idx, line in enumerate(lines, start=1):
        buffer.append(line)
        current_chars += len(line)
        at_boundary = (idx + 1) in boundaries
        if current_chars >= _MAX_CHUNK_CHARS and at_boundary:
            chunks.append(
                CodeChunk(
                    file_path=file_path,
                    language=parsed.language,
                    content="".join(buffer),
                    line_offset=buffer_start,
                    chunk_index=len(chunks),
                    total_chunks=0,  # filled in below
                )
            )
            buffer = []
            buffer_start = idx + 1
            current_chars = 0

    if buffer:
        chunks.append(
            CodeChunk(
                file_path=file_path,
                language=parsed.language,
                content="".join(buffer),
                line_offset=buffer_start,
                chunk_index=len(chunks),
                total_chunks=0,
            )
        )

    total = len(chunks)
    for chunk in chunks:
        chunk.total_chunks = total
    return chunks
