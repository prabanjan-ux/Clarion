from typing import List

from sentence_transformers import CrossEncoder
from models.retrieval_result import RetrievalResult

class RerankerService:

    def __init__(self):
        self.model = None

    def _get_model(self):
        if self.model is None:
            self.model = CrossEncoder("BAAI/bge-reranker-base")
        return self.model

    def rerank(self,query:str,results:List[RetrievalResult],top_k:int = 5)->List[RetrievalResult]:

        if not results:
            return []

        sentence_pairs = [(query,result.document.text) for result in results]
        scores = self._get_model().predict(sentence_pairs)

        reranked_results=[]

        for result, score in zip(results,scores):
            result.score = float(score)
            reranked_results.append(result)

        reranked_results.sort(key=lambda x:x.score,reverse=True)

        return reranked_results[:top_k]