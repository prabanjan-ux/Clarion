# backend/services/vector_store_service.py
"""
vector_store_service.py

Stores and retrieves code chunk embeddings via Postgres + pgvector.
Replaces the old on-disk FAISS index -- nothing to save/load, since
Postgres persists automatically and survives redeploys.
"""
import time
from typing import List

from db import get_connection
from models.embedding_document import EmbeddingDocument
from models.retrieval_result import RetrievalResult


class VectorStoreService:

    def index(
            self,
            repository_id: int,
            documents: List[EmbeddingDocument],
            embeddings: List[List[float]],
    ) -> None:
        """
        Replaces all chunks for this repository with the new set.

        Drops the HNSW index before inserting and rebuilds it after --
        maintaining an HNSW index incrementally on every single row
        insert is expensive on the server side (each insert updates
        the graph structure), which is the likely reason bulk inserts
        were slow even with executemany's built-in pipelining.
        Bulk-inserting first, then building the index once at the
        end, is the standard approach for loading vector data in bulk.

        The embedding parameter is explicitly cast with ::vector in
        SQL rather than relying on psycopg's register_vector() having
        succeeded on this connection -- that registration can silently
        fail to apply in some cases, and when it does, Postgres
        receives a plain array instead of a vector, which either
        errors outright or (worse) succeeds with wrong semantics.
        Casting explicitly makes this correct regardless of adapter
        registration state.
        """
        conn = get_connection()

        t0 = time.time()
        conn.execute("DELETE FROM chunks WHERE repository_id = %s", (repository_id,))
        print(f"[timing] delete existing chunks: {time.time() - t0:.2f}s")

        t0 = time.time()
        conn.execute("DROP INDEX IF EXISTS chunks_embedding_idx;")
        conn.commit()
        print(f"[timing] drop HNSW index: {time.time() - t0:.2f}s")

        rows = []
        for document, embedding in zip(documents, embeddings):
            meta = document.metadata or {}
            rows.append((
                repository_id,
                document.chunk_id,
                meta.get("file_path", "Unknown"),
                meta.get("name"),
                meta.get("symbol_type"),
                meta.get("start_line"),
                meta.get("end_line"),
                document.text,
                embedding,
            ))

        t0 = time.time()
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO chunks
                    (repository_id, chunk_id, file, symbol_name, symbol_type,
                     start_line, end_line, code, embedding)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s::vector)
                """,
                rows,
            )
        conn.commit()
        print(f"[timing] insert {len(rows)} rows: {time.time() - t0:.2f}s")

        t0 = time.time()
        conn.execute("""
            CREATE INDEX IF NOT EXISTS chunks_embedding_idx
                ON chunks USING hnsw (embedding vector_cosine_ops);
        """)
        conn.commit()
        print(f"[timing] rebuild HNSW index: {time.time() - t0:.2f}s")

        conn.close()

    def search(
        self,
        repository_id: int,
        query_embedding: List[float],
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        conn = get_connection()

        rows = conn.execute(
            """
            SELECT chunk_id, file, symbol_name, symbol_type,
                   start_line, end_line, code,
                   1 - (embedding <=> %s::vector) AS similarity
            FROM chunks
            WHERE repository_id = %s
            ORDER BY embedding <=> %s::vector
            LIMIT %s
            """,
            (query_embedding, repository_id, query_embedding, top_k),
        ).fetchall()

        conn.close()

        return [self._row_to_result(row) for row in rows]

    def get_all_documents(self, repository_id: int) -> List[EmbeddingDocument]:
        """
        Fetches every chunk for this repository -- used by BM25Service
        to build its in-memory index on demand.
        """
        conn = get_connection()

        rows = conn.execute(
            """
            SELECT chunk_id, file, symbol_name, symbol_type,
                   start_line, end_line, code
            FROM chunks
            WHERE repository_id = %s
            """,
            (repository_id,),
        ).fetchall()

        conn.close()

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
    def _row_to_result(row) -> RetrievalResult:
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
            score=float(row["similarity"]),
            document=document,
        )