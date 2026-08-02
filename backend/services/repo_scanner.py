import os

from models.file_metadata import FileMetadata

IGNORE_DIRECTORIES = {
    # Version Control
    ".git",
    ".svn",
    ".hg",

    # Dependencies
    "node_modules",
    "vendor",
    "Pods",
    ".gradle",
    ".m2",

    # Python
    "__pycache__",
    "venv",
    ".venv",
    "env",
    ".env",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    ".nox",

    # Build & Distribution
    "build",
    "dist",
    "target",
    "bin",
    "obj",
    "out",
    "release",
    "debug",

    # IDE & Editor
    ".idea",
    ".vscode",
    ".vs",

    # Cache
    ".cache",
    ".sass-cache",
    ".parcel-cache",
    ".next",
    ".nuxt",
    ".turbo",

    # Coverage & Reports
    "coverage",
    "htmlcov",

    # Serverless / Cloud
    ".serverless",
    ".aws-sam",

    # Terraform
    ".terraform",

    # Dart / Flutter
    ".dart_tool",

    # Android
    ".cxx",

    # macOS / Windows
    ".Trash",
    ".Spotlight-V100",
    "$RECYCLE.BIN",
}

IGNORE_EXTENSIONS = {
    # Images
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".svg",
    ".ico",
    ".bmp",
    ".tiff",
    ".tif",
    ".heic",
    ".avif",

    # Videos
    ".mp4",
    ".avi",
    ".mov",
    ".mkv",
    ".webm",
    ".flv",
    ".wmv",
    ".mpeg",
    ".mpg",

    # Audio
    ".mp3",
    ".wav",
    ".flac",
    ".aac",
    ".ogg",
    ".m4a",

    # Archives
    ".zip",
    ".rar",
    ".7z",
    ".tar",
    ".gz",
    ".bz2",
    ".xz",

    # Documents (optional)
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".xls",
    ".xlsx",

    # Executables & Libraries
    ".exe",
    ".dll",
    ".so",
    ".dylib",
    ".msi",
    ".app",

    # Compiled Objects
    ".o",
    ".obj",
    ".a",
    ".lib",
    ".class",
    ".jar",
    ".war",
    ".ear",

    # Binary/Data Files
    ".bin",
    ".dat",
    ".db",
    ".sqlite",
    ".sqlite3",

    # Machine Learning Models
    ".pt",
    ".pth",
    ".ckpt",
    ".onnx",
    ".pb",
    ".h5",
    ".keras",
    ".tflite",
    ".gguf",
    ".safetensors",

    # Fonts
    ".ttf",
    ".otf",
    ".woff",
    ".woff2",
    ".eot",

    # Certificates & Keys (security)
    ".pem",
    ".crt",
    ".cer",
    ".key",
    ".pfx",
    ".p12",

    # Logs
    ".log",

    # Temporary Files
    ".tmp",
    ".temp",
    ".bak",
    ".swp",
    ".swo"
}

LANGUAGE_MAP = {
    # Python
    ".py": "Python",
    ".pyi": "Python Stub",

    # JavaScript / TypeScript
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",

    # React (JavaScript + JSX)
    ".jsx": "JavaScript",

    # TypeScript
    ".ts": "TypeScript",

    # React (TypeScript + JSX)
    ".tsx": "TSX",
    # TSX files use the TSX parser
    ".tsx": "TSX",

    # Java
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin Script",

    # C / C++
    ".c": "C",
    ".h": "C Header",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".hpp": "C++ Header",
    ".hh": "C++ Header",
    ".hxx": "C++ Header",

    # C#
    ".cs": "C#",

    # Go
    ".go": "Go",

    # Rust
    ".rs": "Rust",

    # Swift
    ".swift": "Swift",

    # PHP
    ".php": "PHP",

    # Ruby
    ".rb": "Ruby",

    # Dart / Flutter
    ".dart": "Dart",

    # Scala
    ".scala": "Scala",

    # R
    ".r": "R",

    # MATLAB
    ".m": "MATLAB",

    # Julia
    ".jl": "Julia",

    # Shell
    ".sh": "Shell",
    ".bash": "Bash",
    ".zsh": "Zsh",
    ".fish": "Fish",
    ".ps1": "PowerShell",

    # SQL
    ".sql": "SQL",

    # HTML / CSS
    ".html": "HTML",
    ".htm": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".sass": "SASS",
    ".less": "LESS",

    # XML
    ".xml": "XML",
    ".xaml": "XAML",

    # JSON
    ".json": "JSON",
    ".jsonc": "JSON with Comments",

    # YAML
    ".yaml": "YAML",
    ".yml": "YAML",

    # TOML / INI
    ".toml": "TOML",
    ".ini": "INI",
    ".cfg": "Configuration",
    ".conf": "Configuration",

    # Markdown
    ".md": "Markdown",
    ".mdx": "MDX",
    ".rst": "reStructuredText",

    # Docker
    ".dockerfile": "Docker",

    # GraphQL
    ".graphql": "GraphQL",
    ".gql": "GraphQL",

    # Protocol Buffers
    ".proto": "Protocol Buffers",

    # Terraform
    ".tf": "Terraform",
    ".tfvars": "Terraform Variables",

    # Docker Compose
    ".compose.yaml": "Docker Compose",
    ".compose.yml": "Docker Compose",

    # Vue
    ".vue": "Vue",

    # Svelte
    ".svelte": "Svelte",

    # Lua
    ".lua": "Lua",

    # Perl
    ".pl": "Perl",

    # Haskell
    ".hs": "Haskell",

    # Elixir
    ".ex": "Elixir",
    ".exs": "Elixir Script",

    # Erlang
    ".erl": "Erlang",

    # Assembly
    ".asm": "Assembly",
    ".s": "Assembly",
}

def detect_language(extension: str) -> str:
    return LANGUAGE_MAP.get(extension.lower(), "Unknown")

def scan_repository(repository_path: str):

    scanned_files = []

    for root, dirs, files in os.walk(repository_path):

        # Ignore unwanted folders
        dirs[:] = [
            d for d in dirs
            if d not in IGNORE_DIRECTORIES
        ]

        for file in files:

            extension = os.path.splitext(file)[1]

            if extension.lower() in IGNORE_EXTENSIONS:
                continue

            absolute_path = os.path.join(root, file)

            relative_path = os.path.relpath(
                absolute_path,
                repository_path
            )

            language = detect_language(extension)

            size = os.path.getsize(absolute_path)

            scanned_files.append(

                FileMetadata(
                    file_name=file,
                    relative_path=relative_path,
                    absolute_path=absolute_path,
                    extension=extension,
                    language=language,
                    size=size
                )

            )

    return scanned_files
