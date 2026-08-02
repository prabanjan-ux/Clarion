# backend/services/faiss_service.py
"""
faiss_service.py

Deprecated name, kept only so existing imports
(`from backend.services.faiss_service import FAISSService`) keep
working without touching repository_index_service.py /
repository_qa_service.py. The real implementation now lives in
vector_store_service.py -- update your imports there when convenient
and delete this file.
"""
from services.vector_store_service import VectorStoreService as FAISSService  # noqa: F401






# # backend/services/faiss_service.py
# """
# faiss_service.py
#
# NOTE: FAISS itself has been retired. This class now stores and
# retrieves embeddings via Postgres + pgvector instead of a local
# on-disk index, so re-indexed data survives redeploys on free
# hosting (which wipes local disk). Kept the class name for minimal
# disruption to callers -- consider renaming to VectorStoreService
# in a future pass.
# """
#
# # backend/services/faiss_service.py
# """
# faiss_service.py
#
# Deprecated name, kept only so existing imports
# (`from backend.services.faiss_service import FAISSService`) keep
# working without touching repository_index_service.py /
# repository_qa_service.py. The real implementation now lives in
# vector_store_service.py -- update your imports there when convenient
# and delete this file.
# """
# from backend.services.vector_store_service import VectorStoreService as FAISSService  # noqa: F401
# from typing import List
#
# from backend.db import get_connection
# from backend.models.embedding_document import EmbeddingDocument
# from backend.models.retrieval_result import RetrievalResult
#
#
# class FAISSService:
#
#     def index(
#         self,
#         repository_id: int,
#         documents: List[EmbeddingDocument],
#         embeddings: List[List[float]],
#     ) -> None:
#         """
#         Replaces all chunks for this repository with the new set.
#         """
#         conn = get_connection()
#
#         conn.execute("DELETE FROM chunks WHERE repository_id = %s", (repository_id,))
#
#         for document, embedding in zip(documents, embeddings):
#             meta = document.metadata or {}
#
#             conn.execute(
#                 """
#                 INSERT INTO chunks
#                     (repository_id, chunk_id, file, symbol_name, symbol_type,
#                      start_line, end_line, code, embedding)
#                 VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
#                 """,
#                 (
#                     repository_id,
#                     document.chunk_id,
#                     meta.get("file_path", "Unknown"),
#                     meta.get("name"),
#                     meta.get("symbol_type"),
#                     meta.get("start_line"),
#                     meta.get("end_line"),
#                     document.text,
#                     embedding,
#                 ),
#             )
#
#         conn.commit()
#         conn.close()
#
#     def search(
#         self,
#         repository_id: int,
#         query_embedding: List[float],
#         top_k: int = 5,
#     ) -> List[RetrievalResult]:
#         conn = get_connection()
#
#         rows = conn.execute(
#             """
#             SELECT chunk_id, file, symbol_name, symbol_type,
#                    start_line, end_line, code,
#                    1 - (embedding <=> %s) AS similarity
#             FROM chunks
#             WHERE repository_id = %s
#             ORDER BY embedding <=> %s
#             LIMIT %s
#             """,
#             (query_embedding, repository_id, query_embedding, top_k),
#         ).fetchall()
#
#         conn.close()
#
#         return [self._row_to_result(row) for row in rows]
#
#     def get_all_documents(self, repository_id: int) -> List[EmbeddingDocument]:
#         """
#         Fetches every chunk for this repository as EmbeddingDocuments --
#         used by BM25Service to build its in-memory index on demand.
#         """
#         conn = get_connection()
#
#         rows = conn.execute(
#             """
#             SELECT chunk_id, file, symbol_name, symbol_type,
#                    start_line, end_line, code
#             FROM chunks
#             WHERE repository_id = %s
#             """,
#             (repository_id,),
#         ).fetchall()
#
#         conn.close()
#
#         return [
#             EmbeddingDocument(
#                 chunk_id=row["chunk_id"],
#                 text=row["code"],
#                 metadata={
#                     "file_path": row["file"],
#                     "name": row["symbol_name"],
#                     "symbol_type": row["symbol_type"],
#                     "start_line": row["start_line"],
#                     "end_line": row["end_line"],
#                 },
#             )
#             for row in rows
#         ]
#
#     @staticmethod
#     def _row_to_result(row) -> RetrievalResult:
#         document = EmbeddingDocument(
#             chunk_id=row["chunk_id"],
#             text=row["code"],
#             metadata={
#                 "file_path": row["file"],
#                 "name": row["symbol_name"],
#                 "symbol_type": row["symbol_type"],
#                 "start_line": row["start_line"],
#                 "end_line": row["end_line"],
#             },
#         )
#         return RetrievalResult(
#             chunk_id=row["chunk_id"],
#             score=float(row["similarity"]),
#             document=document,
#         )