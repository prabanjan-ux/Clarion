from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class LanguageDefinition:
    """
    Universal node definitions for a Tree-sitter language.
    """

    class_nodes: set[str]
    function_nodes: set[str]
    method_nodes: set[str]
    interface_nodes: set[str]
    enum_nodes: set[str]
    struct_nodes: set[str]
    variable_nodes: set[str]