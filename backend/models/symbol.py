"""
symbol.py

Universal symbol representation used by the
Tree-sitter parsing pipeline.

A Symbol represents a language construct such as:

- Class
- Function
- Method
- Interface
- Enum
- Struct
- Variable (future)

It is language-independent and acts as the bridge
between parsing and retrieval.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from tree_sitter import Node

from models.file_metadata import FileMetadata


@dataclass(slots=True)
class Symbol:
    """
    Universal representation of a code symbol.
    """

    # Unique identifier
    id: str

    # Symbol name
    name: str

    # class / method / function / interface / enum ...
    symbol_type: str

    # Programming language
    language: str

    # Original Tree-sitter node
    node: Any

    # Repository file information
    file: FileMetadata

    # Source code
    code: str

    # Line numbers
    start_line: int
    end_line: int

    # Parent relationships
    parent_name: Optional[str] = None
    parent_type: Optional[str] = None

    # Documentation
    docstring: Optional[str] = None

    # Imports used by this symbol
    imports: List[str] = field(default_factory=list)

    # Future relationships
    children: List[str] = field(default_factory=list)

    calls: List[str] = field(default_factory=list)

    called_by: List[str] = field(default_factory=list)

    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def line_span(self) -> tuple[int, int]:
        """
        Returns:

            (start_line, end_line)
        """
        return (
            self.start_line,
            self.end_line,
        )

    @property
    def qualified_name(self) -> str:
        """
        Returns

            Class.method

        or

            function
        """

        if self.parent_name:

            return f"{self.parent_name}.{self.name}"

        return self.name

    def is_top_level(self) -> bool:
        """
        Returns True if the symbol has
        no parent.
        """

        return self.parent_name is None

    def to_dict(self) -> dict:
        """
        Convert symbol into a serializable dictionary.
        """

        return {
            "id": self.id,
            "name": self.name,
            "qualified_name": self.qualified_name,
            "symbol_type": self.symbol_type,
            "language": self.language,
            "file": self.file.relative_path,
            "start_line": self.start_line,
            "end_line": self.end_line,
            "parent_name": self.parent_name,
            "parent_type": self.parent_type,
            "imports": self.imports,
            "children": self.children,
            "calls": self.calls,
            "called_by": self.called_by,
            "metadata": self.metadata,
        }

    def __str__(self) -> str:

        return (
            f"{self.symbol_type.upper()} "
            f"{self.qualified_name} "
            f"[{self.start_line}-{self.end_line}]"
        )