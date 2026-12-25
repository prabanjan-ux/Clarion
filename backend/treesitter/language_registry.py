"""
language_registry.py

Central registry of all programming languages supported
by ReporaAI.

Maps the application's language names to the canonical
Tree-sitter language names.
"""

from __future__ import annotations

from typing import Final


# ---------------------------------------------------------
# Application Language -> Tree-sitter Language
# ---------------------------------------------------------

LANGUAGE_MAP: Final[dict[str, str]] = {

    # Python
    "Python": "python",
    "Python Stub": "python",

    # Java
    "Java": "java",

    # JavaScript / TypeScript
    "JavaScript": "javascript",
    "TypeScript": "typescript",
    "TSX": "tsx",

    # C Family
    "C": "c",
    "C Header": "c",
    "C++": "cpp",
    "C++ Header": "cpp",
    "C#": "c_sharp",

    # JVM
    "Kotlin": "kotlin",
    "Scala": "scala",

    # Systems
    "Go": "go",
    "Rust": "rust",
    "Zig": "zig",

    # Web
    "HTML": "html",
    "CSS": "css",
    "SCSS": "scss",
    "SASS": "scss",
    "LESS": "css",
    "Vue": "vue",
    "Svelte": "svelte",

    # Backend
    "PHP": "php",
    "Ruby": "ruby",
    "Dart": "dart",
    "R": "r",
    "MATLAB": "matlab",
    "Julia": "julia",
    "Kotlin Script": "kotlin",
    "Lua": "lua",
    "Perl": "perl",
    "Haskell": "haskell",
    "Elixir": "elixir",
    "Erlang": "erlang",
    "Assembly": "c",

    # Mobile
    "Swift": "swift",

    # Shell
    "Shell": "bash",
    "Bash": "bash",
    "Zsh": "bash",
    "Fish": "bash",
    "PowerShell": "powershell",

    # Config
    "JSON": "json",
    "JSON with Comments": "json",
    "YAML": "yaml",
    "TOML": "toml",
    "INI": "ini",
    "Configuration": "ini",

    # Database
    "SQL": "sql",
}


# ---------------------------------------------------------
# Public API
# ---------------------------------------------------------

def get_tree_sitter_language(
    language: str,
) -> str | None:
    """
    Returns the Tree-sitter language identifier.

    Example
    -------
    >>> get_tree_sitter_language("Python")
    'python'
    """

    return LANGUAGE_MAP.get(language)


def is_supported_language(
    language: str,
) -> bool:
    """
    Returns True if the language is supported.
    """

    return language in LANGUAGE_MAP


def supported_languages() -> list[str]:
    """
    Returns all supported languages.
    """

    return sorted(LANGUAGE_MAP.keys())