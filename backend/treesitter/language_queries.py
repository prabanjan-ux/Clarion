from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LanguageQueries:
    """
    Tree-sitter queries for a language.
    """

    classes: str = ""

    functions: str = ""

    methods: str = ""

    imports: str = ""

    variables: str = ""

    interfaces: str = ""

    enums: str = ""

    structs: str = ""