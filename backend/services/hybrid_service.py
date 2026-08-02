from typing import Dict, List

from models.retrieval_result import RetrievalResult
from services.retriever import Retriever


class HybridService:
    """
    Hybrid Retriever using   (RRF).

    Combines:
    - Semantic Search (FAISS)
    - Keyword Search (BM25)

    Returns a single ranked list of RetrievalResult objects.
    """

    def __init__(
        self,
        faiss_service: Retriever,
        bm25_service: Retriever,
        rrf_k: int = 60
    ):

        self.faiss = faiss_service
        self.bm25 = bm25_service
        self.rrf_k = rrf_k

    def search(
        self,
        query: str,
        query_embedding,
        top_k: int = 5
    ) -> List[RetrievalResult]:

        # -----------------------------------------
        # Retrieve from both systems
        # -----------------------------------------

        faiss_results = self.faiss.search(
            query_embedding,
            top_k=top_k
        )

        bm25_results = self.bm25.search(
            query,
            top_k=top_k
        )

        # -----------------------------------------
        # RRF Score Calculation
        # -----------------------------------------

        fused_scores: Dict[str, float] = {}

        fused_results: Dict[str, RetrievalResult] = {}

        # FAISS contribution
        for rank, result in enumerate(faiss_results, start=1):

            score = 1.0 / (self.rrf_k + rank)

            fused_scores[result.chunk_id] = score

            fused_results[result.chunk_id] = result

        # BM25 contribution
        for rank, result in enumerate(bm25_results, start=1):

            score = 1.0 / (self.rrf_k + rank)

            if result.chunk_id in fused_scores:

                fused_scores[result.chunk_id] += score

            else:

                fused_scores[result.chunk_id] = score

                fused_results[result.chunk_id] = result

        # -----------------------------------------
        # Sort by RRF Score
        # -----------------------------------------

        sorted_chunk_ids = sorted(
            fused_scores,
            key=lambda chunk_id: fused_scores[chunk_id],
            reverse=True
        )

        final_results = []

        for chunk_id in sorted_chunk_ids[:top_k]:

            retrieval_result = fused_results[chunk_id]

            retrieval_result.score = fused_scores[chunk_id]

            final_results.append(retrieval_result)

        return final_results