# backend/builders/chunk_builder.py

from __future__ import annotations

from typing import List

from models.code_chunk import CodeChunk
from models.symbol import Symbol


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