from typing import Dict

from models.code_chunk import CodeChunk
from models.embedding_document import EmbeddingDocument


class ContextService:

    def build_context(self, chunk: CodeChunk) -> EmbeddingDocument:

        context = self._build_context_text(chunk)

        metadata = self._build_metadata(chunk)

        return EmbeddingDocument(
            chunk_id=chunk.id,
            text=context,
            metadata=metadata
        )

    def _build_context_text(self, chunk: CodeChunk) -> str:

        lines = []

        lines.append(f"Language: {chunk.language}")
        lines.append(f"File: {chunk.file_path}")

        if chunk.parent_class:
            lines.append(f"Class: {chunk.parent_class}")

        lines.append(f"Type: {chunk.symbol_type}")
        lines.append(f"Name: {chunk.name}")

        if chunk.imports:
            lines.append("")
            lines.append("Imports:")
            lines.append(", ".join(chunk.imports))

        if chunk.docstring:
            lines.append("")
            lines.append("Docstring:")
            lines.append(chunk.docstring)

        lines.append("")
        lines.append("Code:")
        lines.append(chunk.code)

        return "\n".join(lines)

    def _build_metadata(self, chunk: CodeChunk) -> Dict:

        return {
            "chunk_id": chunk.id,
            "file_path": chunk.file_path,
            "language": chunk.language,
            "symbol_type": chunk.symbol_type,
            "name": chunk.name,
            "parent_class": chunk.parent_class,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line
        }