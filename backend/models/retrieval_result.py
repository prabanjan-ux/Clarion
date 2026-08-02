from dataclasses import dataclass

from models.embedding_document import EmbeddingDocument

@dataclass
class RetrievalResult:

    chunk_id:str
    score:float
    document:EmbeddingDocument

