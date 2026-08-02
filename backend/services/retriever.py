from abc import ABC, abstractmethod
from typing import List

from models.embedding_document import EmbeddingDocument
from models.retrieval_result import RetrievalResult

class Retriever(ABC):

    @abstractmethod
    def index(self,documents:List[EmbeddingDocument]):
        pass

    @abstractmethod
    def search(self,query,top_k=5)->List[RetrievalResult]:
        pass