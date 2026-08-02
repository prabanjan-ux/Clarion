from dataclasses import dataclass
from typing import Dict

@dataclass
class EmbeddingDocument:
    chunk_id : str
    text : str
    metadata : Dict  