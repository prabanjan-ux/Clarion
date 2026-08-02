"""
language_definitions.py

Universal Tree-sitter language definitions.
"""

from __future__ import annotations

from treesitter.language_definition import LanguageDefinition


LANGUAGE_DEFINITIONS: dict[str, LanguageDefinition] = {

    # ======================================================
    # Python
    # ======================================================

    "python": LanguageDefinition(
        class_nodes={
            "class_definition",
        },
        function_nodes={
            "function_definition",
        },
        method_nodes={
            "function_definition",
        },
        interface_nodes=set(),
        enum_nodes=set(),
        struct_nodes=set(),
        variable_nodes={
            "assignment",
        },
    ),

    # ======================================================
    # Java
    # ======================================================

    "java": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes=set(),
        method_nodes={
            "method_declaration",
            "constructor_declaration",
        },
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes=set(),
        variable_nodes={
            "field_declaration",
            "local_variable_declaration",
        },
    ),

    # ======================================================
    # JavaScript
    # ======================================================

    "javascript": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_declaration",
        },
        method_nodes={
            "method_definition",
        },
        interface_nodes=set(),
        enum_nodes=set(),
        struct_nodes=set(),
        variable_nodes={
            "variable_declaration",
            "lexical_declaration",
        },
    ),

    # ======================================================
    # TypeScript
    # ======================================================

    "typescript": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_declaration",
        },
        method_nodes={
            "method_definition",
        },
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes=set(),
        variable_nodes={
            "variable_declaration",
            "lexical_declaration",
        },
    ),

    # ======================================================
    # TSX
    # ======================================================

    "tsx": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_declaration",
        },
        method_nodes={
            "method_definition",
        },
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes=set(),
        variable_nodes={
            "variable_declaration",
            "lexical_declaration",
        },
    ),

    # ======================================================
    # C
    # ======================================================

    "c": LanguageDefinition(
        class_nodes=set(),
        function_nodes={
            "function_definition",
        },
        method_nodes=set(),
        interface_nodes=set(),
        enum_nodes={
            "enum_specifier",
        },
        struct_nodes={
            "struct_specifier",
        },
        variable_nodes={
            "declaration",
        },
    ),

    # ======================================================
    # C++
    # ======================================================

    "cpp": LanguageDefinition(
        class_nodes={
            "class_specifier",
        },
        function_nodes={
            "function_definition",
        },
        method_nodes={
            "function_definition",
        },
        interface_nodes=set(),
        enum_nodes={
            "enum_specifier",
        },
        struct_nodes={
            "struct_specifier",
        },
        variable_nodes={
            "declaration",
        },
    ),

    # ======================================================
    # C#
    # ======================================================

    "c_sharp": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes=set(),
        method_nodes={
            "method_declaration",
            "constructor_declaration",
        },
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes={
            "struct_declaration",
        },
        variable_nodes={
            "field_declaration",
            "local_declaration_statement",
        },
    ),

    # ======================================================
    # Go
    # ======================================================

    "go": LanguageDefinition(
        class_nodes=set(),
        function_nodes={
            "function_declaration",
        },
        method_nodes={
            "method_declaration",
        },
        interface_nodes={
            "interface_type",
        },
        enum_nodes=set(),
        struct_nodes={
            "struct_type",
        },
        variable_nodes={
            "var_declaration",
            "short_var_declaration",
        },
    ),

    # ======================================================
    # Rust
    # ======================================================

    "rust": LanguageDefinition(
        class_nodes=set(),
        function_nodes={
            "function_item",
        },
        method_nodes=set(),
        interface_nodes={
            "trait_item",
        },
        enum_nodes={
            "enum_item",
        },
        struct_nodes={
            "struct_item",
        },
        variable_nodes={
            "let_declaration",
        },
    ),

    # ======================================================
    # Kotlin
    # ======================================================

    "kotlin": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_declaration",
        },
        method_nodes=set(),
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_class_body",
        },
        struct_nodes=set(),
        variable_nodes={
            "property_declaration",
        },
    ),

    # ======================================================
    # Scala
    # ======================================================

    "scala": LanguageDefinition(
        class_nodes={
            "class_definition",
        },
        function_nodes={
            "function_definition",
        },
        method_nodes=set(),
        interface_nodes={
            "trait_definition",
        },
        enum_nodes={
            "enum_definition",
        },
        struct_nodes=set(),
        variable_nodes={
            "val_definition",
            "var_definition",
        },
    ),

    # ======================================================
    # Swift
    # ======================================================

    "swift": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_declaration",
        },
        method_nodes=set(),
        interface_nodes={
            "protocol_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes={
            "struct_declaration",
        },
        variable_nodes={
            "property_declaration",
        },
    ),

    # ======================================================
    # PHP
    # ======================================================

    "php": LanguageDefinition(
        class_nodes={
            "class_declaration",
        },
        function_nodes={
            "function_definition",
        },
        method_nodes={
            "method_declaration",
        },
        interface_nodes={
            "interface_declaration",
        },
        enum_nodes={
            "enum_declaration",
        },
        struct_nodes=set(),
        variable_nodes={
            "property_declaration",
            "variable_name",
        },
    ),

    # ======================================================
    # Ruby
    # ======================================================

    "ruby": LanguageDefinition(
        class_nodes={
            "class",
        },
        function_nodes=set(),
        method_nodes={
            "method",
        },
        interface_nodes=set(),
        enum_nodes=set(),
        struct_nodes=set(),
        variable_nodes={
            "assignment",
        },
    ),
}


def get_language_definition(
    language: str,
) -> LanguageDefinition | None:
    """
    Returns the LanguageDefinition for the given
    Tree-sitter language.
    """

    return LANGUAGE_DEFINITIONS.get(language)