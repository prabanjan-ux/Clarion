"""
tree_sitter_parser.py

Universal Tree-sitter parser.

Responsibilities:
    • Load the appropriate Tree-sitter parser
    • Read the source file
    • Parse the source code
    • Return a ParsedFile

No symbol extraction happens here.
"""

from __future__ import annotations

from pathlib import Path

from tree_sitter import Parser
from tree_sitter_language_pack import get_parser

from models.file_metadata import FileMetadata
from models.parsed_file import ParsedFile
from treesitter.language_registry import get_tree_sitter_language


class TreeSitterParser:

    def __init__(self) -> None:

        self._parser_cache: dict[str, Parser] = {}

    def parse(
        self,
        file_metadata: FileMetadata,
    ) -> ParsedFile:
        """
        Parse a source file into a Tree-sitter syntax tree.
        """

        language = self._resolve_language(
            file_metadata.language
        )

        parser = self._get_parser(
            language
        )

        source_bytes = self._read_source_bytes(
            file_metadata.absolute_path
        )

        # Parse the raw bytes directly -- this is what makes
        # node.start_byte/end_byte line up exactly with source_bytes
        # later in NodeUtils.get_node_text(), with zero re-encoding.
        tree = parser.parse(source_bytes)

        # A decoded str is still kept for any code path that expects
        # ParsedFile.source as text (e.g. logging, debugging,
        # print_tree). errors="replace" here is safe because this
        # string is no longer used for byte-offset slicing -- only
        # source_bytes is.
        source = source_bytes.decode("utf-8", errors="replace")

        return ParsedFile(
            language=language,
            source=source,
            source_bytes=source_bytes,
            tree=tree,
            root=tree.root_node,
            file=file_metadata,
        )

    # -----------------------------------------------------
    # Private Methods
    # -----------------------------------------------------

    def _resolve_language(
        self,
        language: str,
    ) -> str:

        tree_sitter_language = get_tree_sitter_language(
            language
        )

        if tree_sitter_language is None:

            raise ValueError(
                f"Unsupported language: {language}"
            )

        return tree_sitter_language

    def _get_parser(
        self,
        language: str,
    ) -> Parser:

        if language not in self._parser_cache:

            self._parser_cache[language] = get_parser(
                language
            )

        return self._parser_cache[language]

    @staticmethod
    def _read_source_bytes(
        file_path: str,
    ) -> bytes:
        """
        Reads the file as raw bytes.

        Previously this read the file as `str` via
        `Path.read_text(..., errors="ignore")` and later
        re-encoded it back to bytes for `parser.parse()`. That round
        trip is a real footgun: `errors="ignore"` silently *deletes*
        any byte sequence that isn't valid UTF-8 before tree-sitter
        ever sees the file, meaning the tree Tree-sitter builds no
        longer matches the actual file on disk -- any node offsets
        computed from that altered version can drift from the
        original source entirely.

        Reading bytes directly and parsing those same bytes removes
        the round trip: what tree-sitter parses is byte-for-byte
        identical to what's on disk, and there's nothing to
        desynchronize later.
        """

        return Path(file_path).read_bytes()