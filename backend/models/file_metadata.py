from dataclasses import dataclass


@dataclass
class FileMetadata:
    file_name: str
    relative_path: str
    absolute_path: str
    extension: str
    language: str
    size: int