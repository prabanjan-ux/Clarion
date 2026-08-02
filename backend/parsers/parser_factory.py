"""
parser_factory.py

Factory responsible for providing the parser used
to parse source files.

Since ReporaAI now uses Tree-sitter for every
supported language, there is only one parser.
"""

from parsers.tree_sitter_parser import TreeSitterParser


class ParserFactory:

    def __init__(self):

        self._parser = TreeSitterParser()

    def get_parser(self, language: str) -> TreeSitterParser:
        """
        Returns the parser for the given language.

        Parameters
        ----------
        language : str
            Programming language.

        Returns
        -------
        TreeSitterParser
        """

        return self._parser