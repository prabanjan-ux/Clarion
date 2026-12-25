# backend/services/vector_store_service.py
"""
vector_store_service.py

Stores and retrieves code chunk embeddings locally on disk under
STORAGE_BASE_DIR/<repository_id>/ (`documents.json` + `embeddings.npy`),
and performs cosine similarity search with NumPy.
"""
import json
import os
import time
from typing import List

import numpy as np

from config import STORAGE_BASE_DIR
from models.embedding_document import EmbeddingDocument
from models.retrieval_result import RetrievalResult


def _repo_dir(repository_id: int) -> str:
    return os.path.join(STORAGE_BASE_DIR, str(repository_id))


def _documents_path(repository_id: int) -> str:
    return os.path.join(_repo_dir(repository_id), "documents.json")


def _embeddings_path(repository_id: int) -> str:
    return os.path.join(_repo_dir(repository_id), "embeddings.npy")


class VectorStoreService:

    def index(
        self,
        repository_id: int,
        documents: List[EmbeddingDocument],
        embeddings: List[List[float]],
    ) -> None:
        """
        Replaces all locally stored chunks and embeddings for this repository.
        """
        repo_dir = _repo_dir(repository_id)
        os.makedirs(repo_dir, exist_ok=True)

        t0 = time.time()
        serialized_docs = []
        for document in documents:
            meta = document.metadata or {}
            serialized_docs.append({
                "chunk_id": document.chunk_id,
                "file": meta.get("file_path", "Unknown"),
                "symbol_name": meta.get("name"),
                "symbol_type": meta.get("symbol_type"),
                "start_line": meta.get("start_line"),
                "end_line": meta.get("end_line"),
                "code": document.text,
            })

        docs_path = _documents_path(repository_id)
        docs_tmp = f"{docs_path}.tmp"
        with open(docs_tmp, "w", encoding="utf-8") as f:
            json.dump(serialized_docs, f)
        os.replace(docs_tmp, docs_path)

        emb_array = np.asarray(embeddings, dtype=np.float32)
        emb_path = _embeddings_path(repository_id)
        emb_tmp = f"{emb_path}.tmp.npy"
        np.save(emb_tmp, emb_array)
        os.replace(emb_tmp, emb_path)

        print(f"[timing] wrote {len(serialized_docs)} local chunks: {time.time() - t0:.2f}s")

    def search(
        self,
        repository_id: int,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        if top_k <= 0 or not query_embedding:
            return []

        docs_path = _documents_path(repository_id)
        emb_path = _embeddings_path(repository_id)
        if not os.path.exists(docs_path) or not os.path.exists(emb_path):
            return []

        with open(docs_path, "r", encoding="utf-8") as f:
            rows = json.load(f)
        if not rows:
            return []

        matrix = np.load(emb_path)
        if matrix.size == 0:
            return []

        query_vec = np.asarray(query_embedding, dtype=np.float32)
        query_norm = float(np.linalg.norm(query_vec))
        if query_norm == 0.0:
            return []
        query_vec = query_vec / query_norm

        norms = np.linalg.norm(matrix, axis=1)
        safe_norms = np.where(norms == 0.0, 1.0, norms)
        similarities = (matrix @ query_vec) / safe_norms

        limit = min(top_k, len(rows))
        top_indices = np.argsort(similarities)[::-1][:limit]

        return [
            self._row_to_result(rows[int(idx)], float(similarities[int(idx)]))
            for idx in top_indices
        ]

    def get_all_documents(self, repository_id: int) -> List[EmbeddingDocument]:
        """
        Loads every chunk for this repository from local storage -- used by
        BM25Service to build its in-memory index on demand.
        """
        docs_path = _documents_path(repository_id)
        if not os.path.exists(docs_path):
            return []

        with open(docs_path, "r", encoding="utf-8") as f:
            rows = json.load(f)

        return [
            EmbeddingDocument(
                chunk_id=row["chunk_id"],
                text=row["code"],
                metadata={
                    "file_path": row["file"],
                    "name": row["symbol_name"],
                    "symbol_type": row["symbol_type"],
                    "start_line": row["start_line"],
                    "end_line": row["end_line"],
                },
            )
            for row in rows
        ]

    @staticmethod
    def _row_to_result(row, similarity: float) -> RetrievalResult:
        document = EmbeddingDocument(
            chunk_id=row["chunk_id"],
            text=row["code"],
            metadata={
                "file_path": row["file"],
                "name": row["symbol_name"],
                "symbol_type": row["symbol_type"],
                "start_line": row["start_line"],
                "end_line": row["end_line"],
            },
        )
        return RetrievalResult(
            chunk_id=row["chunk_id"],
            score=similarity,
            document=document,
        )
