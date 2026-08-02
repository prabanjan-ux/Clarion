"""
universal_extractor.py

Universal Tree-sitter symbol extractor.

Responsibilities
----------------
- Traverse a Tree-sitter AST.
- Identify semantic nodes.
- Convert them into Symbol objects.

This class does NOT build CodeChunks or embeddings.
"""

from __future__ import annotations

from typing import Any

from tree_sitter import Node

from models.parsed_file import ParsedFile
from models.symbol import Symbol
from treesitter.language_definitions import get_language_definition
from treesitter.node_utils import NodeUtils


class UniversalExtractor:
    """
    Extract semantic symbols from a parsed source file.
    """

    def __init__(self) -> None:
        self._parsed_file: ParsedFile | None = None
        self._definition: Any = None
        self._symbols: list[Symbol] = []

    # =====================================================
    # Public API
    # =====================================================

    def extract(
        self,
        parsed_file: ParsedFile,
    ) -> list[Symbol]:
        """
        Extract all symbols from a parsed file.
        """

        self._parsed_file = parsed_file

        self._definition = get_language_definition(
            parsed_file.language
        )

        self._symbols.clear()

        if self._definition is None:
            return []

        self._traverse(parsed_file.root)

        return self._symbols

    # =====================================================
    # Traversal
    # =====================================================

    def _traverse(
        self,
        root: Node,
    ) -> None:
        """
        Walk every named node in the syntax tree.
        """

        for node in NodeUtils.walk_named(root):
            self._dispatch(node)

    # =====================================================
    # Dispatcher
    # =====================================================
    def _dispatch(
            self,
            node: Node,
    ) -> None:
        """
        Convert supported Tree-sitter nodes into Symbols.
        """

        # -------------------------------------------------
        # JavaScript / TypeScript Arrow Functions
        # -------------------------------------------------
        if node.type == "variable_declarator":

            value = (
                    node.child_by_field_name("value")
                    or node.child_by_field_name("initializer")
            )

            if value is not None and value.type in (
                    "arrow_function",
                    "function",
                    "function_expression",
            ):

                symbol = self._build_symbol(
                    node=node,
                    symbol_type="function",
                )

                if symbol is not None:
                    self._symbols.append(symbol)

                return

        # -------------------------------------------------
        # Existing logic
        # -------------------------------------------------

        symbol_type = self._resolve_symbol_type(
            NodeUtils.get_node_type(node)
        )

        if symbol_type is None:
            return

        symbol = self._build_symbol(
            node=node,
            symbol_type=symbol_type,
        )

        if symbol is not None:
            self._symbols.append(symbol)

    def _extract_parent(
            self,
            node: Node,
    ) -> tuple[str | None, str | None]:
        """
        Find the nearest enclosing symbol.
        """

        parent = node.parent

        while parent is not None:

            symbol_type = self._resolve_symbol_type(
                NodeUtils.get_node_type(parent)
            )

            if symbol_type is not None:

                identifier = NodeUtils.get_identifier(parent)

                if identifier is not None:
                    return (
                        NodeUtils.get_node_text(
                            identifier,
                            self._parsed_file.source_bytes,
                        ),
                        symbol_type,
                    )

            parent = parent.parent

        return None, None

    def _resolve_definition_node(
            self,
            node: Node,
    ) -> Node:
        """
        Expands a node to include its enclosing decorator(s), if any.

        Tree-sitter wraps a decorated function/class in a
        `decorated_definition` node:

            decorated_definition
            ├── decorator        (@chat_bp.route("/chat", methods=["POST"]))
            ├── decorator        (@jwt_required())
            └── function_definition   (def chat(): ...)

        `function_definition`'s own byte range starts at `def`, NOT at
        the `@` line(s) above it. Extracting code/line-span from the
        inner node alone silently drops every decorator -- which means
        a Flask route handler's embedded chunk never contains the
        actual route path or HTTP method it's registered under.

        If this node's direct parent is a `decorated_definition`, we
        use the parent's range instead so decorators are included.
        Name extraction is untouched -- `_extract_name` still reads
        from the original inner node, since that's where the `name`
        field actually lives.
        """

        parent = node.parent

        if parent is not None and parent.type == "decorated_definition":
            return parent

        return node

    def _extract_code(
            self,
            node: Node,
    ) -> str:
        """
        Extract the source code represented by the node.
        """

        return NodeUtils.get_node_text(
            node,
            self._parsed_file.source_bytes,
        )

    def _extract_line_numbers(
            self,
            node: Node,
    ) -> tuple[int, int]:
        """
        Extract start and end line numbers.
        """

        return (
            NodeUtils.get_start_line(node),
            NodeUtils.get_end_line(node),
        )


    def _extract_name(
            self,
            node: Node,
    ) -> str | None:
        """
        Extract the identifier name of a symbol.
        """

        identifier = NodeUtils.get_identifier(node)

        if identifier is None:
            return None

        return NodeUtils.get_node_text(
            identifier,
            self._parsed_file.source_bytes,
        )

    # =====================================================
    # Symbol Type Resolver
    # =====================================================

    def _resolve_symbol_type(
        self,
        node_type: str,
    ) -> str | None:
        """
        Resolve a Tree-sitter node type into a universal
        symbol type.
        """

        definition = self._definition

        if node_type in definition.class_nodes:
            return "class"

        if node_type in definition.function_nodes:
            return "function"

        if node_type in definition.method_nodes:
            return "method"

        if node_type in definition.interface_nodes:
            return "interface"

        if node_type in definition.enum_nodes:
            return "enum"

        if node_type in definition.struct_nodes:
            return "struct"

        if node_type in definition.variable_nodes:
            return "variable"

        return None

    # =====================================================
    # Symbol Builder
    # =====================================================

    def _build_symbol(
            self,
            *,
            node: Node,
            symbol_type: str,
    ) -> Symbol | None:
        """
        Build a Symbol from a Tree-sitter node.
        """

        name = self._extract_name(node)

        if name is None:
            return None

        parent_name, parent_type = self._extract_parent(node)

        # Use the decorator-inclusive range (if any) for code/lines,
        # while name/parent resolution above stays keyed to the
        # original inner node.
        definition_node = self._resolve_definition_node(node)

        start_line, end_line = self._extract_line_numbers(definition_node)

        return Symbol(
            id=None,
            name=name,
            symbol_type=symbol_type,
            language=self._parsed_file.language,
            node=node,
            file=self._parsed_file.file,
            code=self._extract_code(definition_node),
            start_line=start_line,
            end_line=end_line,
            parent_name=parent_name,
            parent_type=parent_type,
        )