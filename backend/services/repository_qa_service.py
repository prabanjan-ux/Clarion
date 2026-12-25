# backend/services/repository_qa_service.py
from typing import Dict, Any, List

from services.embedding_service import EmbeddingService
from services.faiss_service import FAISSService
from services.bm25_service import BM25Service
from services.hybrid_service import HybridService
from services.reranker_service import RerankerService
from builders.prompt_builder import PromptBuilder
from services.llm_service import LLMService


class RepositoryQAService:
    """
    Orchestrates: Local storage (vector + BM25 source) -> Hybrid Retrieval
    -> Rerank -> Prompt -> Gemini -> Answer
    """

    def __init__(
        self,
        rrf_k: int = 60,
        top_k_retrieval: int = 15,
        top_k_rerank: int = 5,
    ):
        self.rrf_k = rrf_k
        self.top_k_retrieval = top_k_retrieval
        self.top_k_rerank = top_k_rerank

        self.embedding_service = EmbeddingService()
        self.faiss_service = FAISSService()
        self.reranker_service = RerankerService()
        self.prompt_builder = PromptBuilder()
        self.llm_service = LLMService()

    def ask(
            self,
            repository_id: int,
            question: str,
            history: list[dict] | None = None,
    ) -> Dict[str, Any]:
        # 1. Confirm this repository actually has indexed chunks
        all_documents = self.faiss_service.get_all_documents(repository_id)

        if not all_documents:
            raise FileNotFoundError(
                f"Repository (id={repository_id}) has not been indexed yet."
            )

        # 2. Build BM25 fresh, in-memory, from local storage
        bm25_service = BM25Service()
        bm25_service.build_from_documents(all_documents)

        # 3. Hybrid retrieval
        hybrid_service = HybridService(
            faiss_service=_ScopedVectorSearch(self.faiss_service, repository_id),
            bm25_service=bm25_service,
            rrf_k=self.rrf_k,
        )

        query_embedding = self.embedding_service.generate_embedding_from_text(question)

        retrieved_results = hybrid_service.search(
            query=question,
            query_embedding=query_embedding,
            top_k=self.top_k_retrieval,
        )

        # 4. Re-rank
        reranked_results = self.reranker_service.rerank(
            query=question,
            results=retrieved_results,
            top_k=self.top_k_rerank,
        )

        # 5. Prompt (now history-aware) + generate
        prompt = self.prompt_builder.build_prompt(
            question=question,
            results=reranked_results,
            history=history,
        )
        answer = self.llm_service.generate_answer(prompt)

        return {
            "answer": answer,
            "sources": self._extract_sources(reranked_results),
        }

    def _extract_sources(self, results: List[Any]) -> List[Dict[str, Any]]:
        sources = []
        for result in results:
            doc = result.document
            meta = doc.metadata or {}
            sources.append({
                "file": meta.get("file_path", "Unknown"),
                "symbol_name": meta.get("name"),
                "symbol_type": meta.get("symbol_type"),
                "start_line": meta.get("start_line"),
                "end_line": meta.get("end_line"),
            })
        return sources


class _ScopedVectorSearch:
    """
    Thin adapter so HybridService (which expects a `.search(query_embedding, top_k)`
    interface with no repository_id) can call the local-storage-backed FAISSService,
    which now requires repository_id on every query.
    """

    def __init__(self, faiss_service: FAISSService, repository_id: int):
        self._faiss_service = faiss_service
        self._repository_id = repository_id

    def search(self, query_embedding, top_k: int = 5):
        return self._faiss_service.search(self._repository_id, query_embedding, top_k)