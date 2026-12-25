# backend/services/bm25_service.py
"""
bm25_service.py

No longer persists to disk (pickle). BM25 is cheap to rebuild --
milliseconds even for a few thousand chunks -- so it's built fresh
in-memory from documents loaded from local storage each time a
repository is queried.
"""
from typing import List

from rank_bm25 import BM25Okapi

from models.embedding_document import EmbeddingDocument
from models.retrieval_result import RetrievalResult
from services.retriever import Retriever


class BM25Service(Retriever):

    def __init__(self):
        self.documents: List[EmbeddingDocument] = []
        self.tokenized_documents = []
        self.bm25 = None

    def build_from_documents(self, documents: List[EmbeddingDocument]) -> None:
        self.documents = documents
        self.tokenized_documents = [
            self._tokenize(document.text) for document in documents
        ]
        self.bm25 = BM25Okapi(self.tokenized_documents) if self.tokenized_documents else None

    def index(self, documents: List[EmbeddingDocument], embeddings=None) -> None:
        # Kept for Retriever interface compatibility -- delegates to
        # build_from_documents since there's no separate save step anymore.
        self.build_from_documents(documents)

    def search(self, query: str, top_k: int = 5) -> List[RetrievalResult]:
        if self.bm25 is None:
            return []

        query_tokens = self._tokenize(query)
        scores = self.bm25.get_scores(query_tokens)
        ranked = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:top_k]

        results = []
        for idx, score in ranked:
            document = self.documents[idx]
            results.append(
                RetrievalResult(chunk_id=document.chunk_id, score=float(score), document=document)
            )
        return results

    def _tokenize(self, text) -> List[str]:
        return text.lower().split()