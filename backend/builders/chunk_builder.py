# backend/builders/chunk_builder.py

from __future__ import annotations

from typing import List

from models.code_chunk import CodeChunk
from models.symbol import Symbol
from models.file_metadata import FileMetadata


class ChunkBuilder:
    """
    Converts extracted Symbols into CodeChunks.
    """

    def build(
        self,
        symbol: Symbol,
    ) -> CodeChunk:

        # Use relative_path (or absolute_path) to ensure file_path is a string
        file_path_str = symbol.file.relative_path if symbol.file else ""

        return CodeChunk(
            id=self._build_chunk_id(symbol),
            name=symbol.name,
            symbol_type=symbol.symbol_type,
            code=symbol.code,
            file_path=file_path_str,
            language=symbol.language,
            start_line=symbol.start_line,
            end_line=symbol.end_line,
            parent_class=self._parent_class(symbol),
            docstring=symbol.docstring or "",
            imports=symbol.imports,
        )

    def build_many(
        self,
        symbols: List[Symbol],
    ) -> List[CodeChunk]:

        return [
            self.build(symbol)
            for symbol in symbols
        ]

    def build_fallback_chunks(
        self,
        file: FileMetadata,
        max_lines: int = 100,
        max_chars: int = 8000,
        overlap_lines: int = 0,
    ) -> List[CodeChunk]:
        """
        Split a file into bounded text chunks when Tree-sitter cannot
        extract symbols. Chunks are cut at line boundaries and also
        respect max_chars for unusually long or non-code text.
        """
        try:
            text = open(file.absolute_path, "rb").read().decode(
                "utf-8",
                errors="replace",
            )
        except OSError:
            return []

        if not text.strip():
            return []

        source_lines = text.splitlines(keepends=True)
        line_chunks: list[tuple[int, int, str]] = []
        current_lines: list[str] = []
        current_start = 1
        current_chars = 0

        for line_number, line in enumerate(source_lines, start=1):
            if current_lines and (
                len(current_lines) >= max_lines
                or current_chars + len(line) > max_chars
            ):
                line_chunks.append((
                    current_start,
                    line_number - 1,
                    "".join(current_lines),
                ))
                overlap = current_lines[-overlap_lines:] if overlap_lines > 0 else []
                current_lines = overlap.copy()
                current_start = max(current_start, line_number - len(overlap))
                current_chars = sum(len(item) for item in current_lines)

            if not current_lines:
                current_start = line_number

            current_lines.append(line)
            current_chars += len(line)

            if len(line) > max_chars:
                for offset in range(0, len(line), max_chars):
                    piece = line[offset:offset + max_chars]
                    line_chunks.append((line_number, line_number, piece))
                current_lines = []
                current_chars = 0
                current_start = line_number + 1

        if current_lines:
            line_chunks.append((
                current_start,
                len(source_lines),
                "".join(current_lines),
            ))

        chunks: list[CodeChunk] = []
        file_name = file.file_name.rsplit(".", 1)[0] or file.file_name

        for index, (start_line, end_line, code) in enumerate(line_chunks, start=1):
            chunks.append(CodeChunk(
                id=f"{file.relative_path}::text::{index}",
                name=f"{file_name}-part-{index}",
                symbol_type="text",
                code=code,
                file_path=file.relative_path,
                language=file.language,
                start_line=start_line,
                end_line=max(start_line, end_line),
            ))

        return chunks

    # ---------------------------------------------------------
    # Private Methods
    # ---------------------------------------------------------

    def _build_chunk_id(
        self,
        symbol: Symbol,
    ) -> str:

        file_path_str = symbol.file.relative_path if symbol.file else ""

        if symbol.parent_name:

            return (
                f"{file_path_str}"
                f"::{symbol.parent_name}"
                f"::{symbol.name}"
            )

        return (
            f"{file_path_str}"
            f"::{symbol.name}"
        )

    def _parent_class(
        self,
        symbol: Symbol,
    ) -> str | None:

        if symbol.parent_type == "class":
            return symbol.parent_name

        return None