"""
node_utils.py

Universal Tree-sitter utility functions.

Purpose:
--------
Provides helper methods for interacting with Tree-sitter nodes.

Every future module should use NodeUtils instead of directly
accessing the Tree-sitter API.

Used by:

- Universal Extractor
- Chunk Builder
- Parent-Child Retrieval
- Graph Builder
- Call Graph
- Dependency Graph
"""

from __future__ import annotations

from typing import List, Optional, Tuple, Union

from tree_sitter import Node


class NodeUtils:
    """
    Utility helper for Tree-sitter nodes.

    All methods are language-independent.
    """

    @classmethod
    def get_node_type(cls, node: Node) -> str:
        """
        Returns the node type.

        Example:
            class_declaration
            function_definition
            method_definition
        """
        return node.type

    @classmethod
    def get_node_text(cls, node: Node, source: Union[str, bytes]) -> str:
        """
        Returns the exact source code represented by the node.

        Example:

            class User {

            }

        IMPORTANT:
        Tree-sitter's `start_byte`/`end_byte` are UTF-8 *byte* offsets,
        not Python string *character* offsets. Slicing a decoded `str`
        with them silently mis-aligns for any file containing multi-byte
        characters (emoji, accented characters, non-Latin scripts) —
        anything after the first multi-byte character gets shifted and
        the resulting text is corrupted.

        To fix this correctly, we slice the raw UTF-8 bytes and decode
        after slicing. `source` may be passed as either `str` or `bytes`:
        - `bytes` is preferred (no re-encoding cost per call).
        - `str` is still accepted for backwards compatibility with
          existing callers, but is encoded to UTF-8 on every call,
          which is wasteful for large files called repeatedly. Prefer
          threading the original encoded bytes through (e.g. storing
          `source_bytes` on ParsedFile) where possible.
        """

        source_bytes = (
            source.encode("utf-8") if isinstance(source, str) else source
        )

        return source_bytes[node.start_byte:node.end_byte].decode(
            "utf-8", errors="replace"
        )

    @classmethod
    def get_start_line(cls, node: Node) -> int:
        """
        Returns the starting line number (1-based).
        """
        return node.start_point[0] + 1

    @classmethod
    def get_end_line(cls, node: Node) -> int:
        """
        Returns the ending line number (1-based).
        """
        return node.end_point[0] + 1

    @classmethod
    def get_line_span(cls, node: Node) -> Tuple[int, int]:
        """
        Returns:

            (start_line, end_line)
        """
        return (
            cls.get_start_line(node),
            cls.get_end_line(node)
        )

    @classmethod
    def is_named_node(cls, node: Node) -> bool:
        """
        Returns True if this is a named node.

        Tree-sitter anonymous nodes include:

            {
            }
            (
            )
            ;
            ,

        We usually ignore them.
        """
        return node.is_named

    @classmethod
    def get_parent(cls, node: Node) -> Optional[Node]:
        """
        Returns the parent node.

        Returns None if this is the root.
        """
        return node.parent

    @classmethod
    def get_named_children(cls, node: Node) -> List[Node]:
        """
        Returns only named children.

        Ignores punctuation and anonymous nodes.
        """
        return list(node.named_children)

    @classmethod
    def get_all_children(cls, node: Node) -> List[Node]:
        """
        Returns all children,
        including anonymous nodes.
        """
        return list(node.children)

    @classmethod
    def find_first_child_by_type(
        cls,
        node: Node,
        node_type: str
    ) -> Optional[Node]:
        """
        Finds the first child having the given type.

        Example:

            identifier

            class_body

            function_definition
        """
        for child in node.named_children:

            if child.type == node_type:
                return child

        return None


    @classmethod
    def find_children_by_type(
        cls,
        node: Node,
        node_type: str
    ) -> List[Node]:
        """
        Returns all direct named children
        having the specified type.
        """

        return [
            child
            for child in node.named_children
            if child.type == node_type
        ]

    @classmethod
    def find_parent_by_type(
        cls,
        node: Node,
        node_type: str
    ) -> Optional[Node]:
        """
        Walk upwards until a parent of the
        requested type is found.
        """

        current = node.parent

        while current is not None:

            if current.type == node_type:
                return current

            current = current.parent

        return None

    @classmethod
    def walk(
        cls,
        node: Node
    ):
        """
        Depth-first traversal.

        Yields every node.
        """

        yield node

        for child in node.children:
            yield from cls.walk(child)

    @classmethod
    def walk_named(
        cls,
        node: Node
    ):
        """
        Depth-first traversal.

        Yields only named nodes.
        """

        if node.is_named:
            yield node

        for child in node.named_children:
            yield from cls.walk_named(child)

    @classmethod
    def find_descendants_by_type(
        cls,
        node: Node,
        node_type: str
    ) -> List[Node]:
        """
        Finds every descendant having
        the requested type.
        """

        return [
            descendant
            for descendant in cls.walk_named(node)
            if descendant.type == node_type
        ]

    @classmethod
    def iter_siblings(
        cls,
        node: Node
    ):
        """
        Iterate through siblings
        starting from this node.
        """

        current = node

        while current is not None:

            yield current

            current = current.next_named_sibling

    @classmethod
    def get_identifier(
        cls,
        node: Node
    ) -> Optional[Node]:
        """
        Returns the identifier node if present.

        Useful for:

        class names

        function names

        variable names

        NOTE:
        For wrapper nodes such as `lexical_declaration` or
        `variable_declaration` (e.g. `const CONTEXTS = [...]`), the
        identifier is NOT a direct child — it's nested one level
        deeper inside a `variable_declarator` child
        (`lexical_declaration -> variable_declarator -> identifier`).
        Previously this method only checked direct children and
        returned None for these cases, silently dropping the symbol
        entirely. We now fall through to the nested declarator when
        a direct identifier isn't found.
        """

        identifier = node.child_by_field_name("name")

        if identifier is not None:
            return identifier

        direct = cls.find_first_child_by_type(
            node,
            "identifier"
        )

        if direct is not None:
            return direct

        # Handle `const X = ...` / `let X = ...` style wrappers where
        # the identifier lives inside a nested `variable_declarator`.
        declarator = cls.find_first_child_by_type(
            node,
            "variable_declarator"
        )

        if declarator is not None:
            return cls.get_identifier(declarator)

        return None

    @classmethod
    def get_identifier_text(
        cls,
        node: Node,
        source: Union[str, bytes]
    ) -> Optional[str]:
        """
        Returns the identifier text.

        Example:

            login

            UserService

            verifyToken
        """

        identifier = cls.get_identifier(node)

        if identifier is None:
            return None

        return cls.get_node_text(
            identifier,
            source
        )

    @classmethod
    def print_tree(
        cls,
        node: Node,
        source: Union[str, bytes],
        indent: int = 0
    ):
        """
        Pretty-print the AST.

        Extremely useful while developing
        new language support.
        """

        prefix = "    " * indent

        print(
            f"{prefix}"
            f"{node.type}"
            f" [{cls.get_start_line(node)}:"
            f"{cls.get_end_line(node)}]"
        )

        for child in node.named_children:

            cls.print_tree(
                child,
                source,
                indent + 1
            )