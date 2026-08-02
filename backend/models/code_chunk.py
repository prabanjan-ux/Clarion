from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class CodeChunk:

    id: str
    name: str
    symbol_type: str
    code: str
    file_path: str
    language: str
    start_line: int
    end_line: int
    parent_class: Optional[str] = None
    docstring: str = ""
    imports: List[str] = field(default_factory=list)