from dataclasses import dataclass
from typing import Any

from models.file_metadata import FileMetadata


@dataclass(slots=True)
class ParsedFile:

    language: str

    source: str

    source_bytes: bytes

    tree: Any

    root: Any

    file: FileMetadata